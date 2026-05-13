"""SlicerSOFA + SlicerROS2 integration demo.

Loads a deformable organ in SOFA (same coordinate system as Slicer),
subscribes via SlicerROS2 to the TF frame ``wrist -> tip`` published
by the Touch haptic device driver, and drives the organ deformation
from the stylus pose through a spring coupling.

SOFA world = Slicer world (no coordinate transform). The organ is
placed at a configurable position that should be within the Phantom
Omni's reachable workspace.

Usage (normally launched via ``scripts/sofa-ros-demo.sh``)::

    Slicer --python-script sofa_ros_demo.py

Env vars:
    ORGAN_MESH    Optional absolute path to a Gmsh ``.msh`` tetrahedral
                  mesh. If unset, a procedural elastic cuboid is used.
    TF_NODE       MRML node name of the SlicerROS2 TF lookup
                  (default ``ros2:tf2lookup:wristTotip``).
    ORGAN_POS     Organ centroid as ``x,y,z`` in mm (Slicer world).
                  Default ``0,200,50``.
    HAPTICS       Set to ``1`` to enable force feedback via CRTK
                  ``/arm/servo_cf`` (default ``1``).
    HAPTIC_SCALE  Force scaling factor (default ``0.5``).
"""

import os
import numpy as np
import qt
import slicer
import vtk

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
_pos_str = os.environ.get("ORGAN_POS", "0,200,50")
ORGAN_CENTROID_MM = np.array([float(x) for x in _pos_str.split(",")])
ORGAN_TARGET_EXTENT_MM = 80.0
INTERACTION_RADIUS_MM = 25.0  # repulsive force starts at this distance
CONTACT_STIFFNESS = 5000.0    # peak force per DOF at center
HAPTICS_ENABLED = os.environ.get("HAPTICS", "0") == "1"
HAPTIC_SCALE = float(os.environ.get("HAPTIC_SCALE", "0.03"))
SIM_STEP_SEC = 0.02

TF_NODE_NAME = os.environ.get("TF_NODE", "ros2:tf2lookup:wristTotip")
ORGAN_MESH_PATH = os.environ.get("ORGAN_MESH", "")

# ---------------------------------------------------------------------------
# SOFA import via the SlicerSOFA scripted module's environment helper.
# ---------------------------------------------------------------------------
try:
    from SofaEnvironment import Sofa  # noqa: F401
    import Sofa
    import Sofa.Core
    import Sofa.Simulation
    import SofaRuntime
except ImportError as exc:
    slicer.util.errorDisplay(
        "Could not import SOFA. Make sure SlicerSOFA is on the module "
        "path and SOFA_ROOT is set. Underlying error: {}".format(exc)
    )
    raise

REQUIRED_PLUGINS = [
    "Sofa.Component.AnimationLoop",
    "Sofa.Component.Collision.Detection.Algorithm",
    "Sofa.Component.Collision.Detection.Intersection",
    "Sofa.Component.Collision.Geometry",
    "Sofa.Component.Collision.Response.Contact",
    "Sofa.Component.Constraint.Projective",
    "Sofa.Component.Engine.Select",
    "Sofa.Component.IO.Mesh",
    "Sofa.Component.LinearSolver.Iterative",
    "Sofa.Component.Mass",
    "Sofa.Component.ODESolver.Backward",
    "Sofa.Component.SolidMechanics.FEM.Elastic",
    "Sofa.Component.SolidMechanics.Spring",
    "Sofa.Component.StateContainer",
    "Sofa.Component.Topology.Container.Dynamic",
    "Sofa.Component.Visual",
    "Sofa.GL.Component.Rendering3D",
]


# ---------------------------------------------------------------------------
# Haptic force output via file (read by haptic_bridge.py in a separate process)
# ---------------------------------------------------------------------------
HAPTIC_FORCE_FILE = os.environ.get("HAPTIC_FORCE_FILE", "/tmp/sofa_haptic_force")


class HapticWriter:
    """Writes force values to a temp file, read by haptic_bridge.py."""

    def __init__(self):
        try:
            with open(HAPTIC_FORCE_FILE, "w") as f:
                f.write("0.0 0.0 0.0\n")
            print("[sofa-ros-demo] haptic force output: {}".format(HAPTIC_FORCE_FILE))
        except Exception as exc:
            print("[sofa-ros-demo] haptic file init failed: {}".format(exc))

    def publish_force(self, fx, fy, fz):
        try:
            with open(HAPTIC_FORCE_FILE, "w") as f:
                f.write("{} {} {}\n".format(fx, fy, fz))
        except Exception:
            pass

    def zero(self):
        self.publish_force(0.0, 0.0, 0.0)


# ---------------------------------------------------------------------------
# Mesh helpers
# ---------------------------------------------------------------------------
def _load_mesh_bbox(mesh_path):
    coords = []
    with open(mesh_path) as fh:
        in_nodes = False
        for line in fh:
            tok = line.strip()
            if tok == "$Nodes":
                in_nodes = True
                continue
            if tok == "$EndNodes":
                break
            if not in_nodes:
                continue
            parts = tok.split()
            if len(parts) >= 4:
                try:
                    coords.append([float(parts[1]), float(parts[2]), float(parts[3])])
                except ValueError:
                    continue
    if not coords:
        raise RuntimeError("No nodes in {}".format(mesh_path))
    arr = np.asarray(coords)
    return arr.min(axis=0), arr.max(axis=0)


def _rough_registration(mesh_path):
    if not mesh_path or not os.path.isfile(mesh_path):
        return 1.0, np.zeros(3)
    lo, hi = _load_mesh_bbox(mesh_path)
    centroid = 0.5 * (lo + hi)
    extent = float(np.max(hi - lo))
    if extent <= 0.0:
        return 1.0, np.zeros(3)
    scale = ORGAN_TARGET_EXTENT_MM / extent
    translation = ORGAN_CENTROID_MM - scale * centroid
    return scale, translation


# ---------------------------------------------------------------------------
# Custom SOFA ForceField: repulsive sphere around the tip
# ---------------------------------------------------------------------------
class TipRepulsionForceField(Sofa.Core.ForceFieldVec3d):
    """Applies repulsive forces to DOFs inside the tip sphere.

    Unlike the old position-constraint approach, this runs inside
    SOFA's solver loop so the FEM naturally restores shape when the
    tip moves away — no permanent bumps."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.tip_pos = None
        self.last_reaction = np.zeros(3)

    def addForce(self, params, forces, positions, velocities):
        if self.tip_pos is None:
            return
        tip = np.array(self.tip_pos, dtype=np.float64)
        pos = np.array(positions.value)
        diff = pos - tip
        dists = np.linalg.norm(diff, axis=1)
        mask = (dists > 0.0) & (dists < INTERACTION_RADIUS_MM)
        if not np.any(mask):
            self.last_reaction = np.zeros(3)
            return
        # Smooth cubic falloff: t^2 * (3 - 2t) (Hermite smoothstep).
        # Gives nonzero slope at boundary for immediate resistance,
        # smooth ramp to max at center.
        t = 1.0 - dists[mask] / INTERACTION_RADIUS_MM
        magnitude = CONTACT_STIFFNESS * t * t * (3.0 - 2.0 * t)
        direction = diff[mask] / dists[mask, np.newaxis]
        contact_forces = direction * magnitude[:, np.newaxis]
        with forces.writeable() as f:
            f[mask] += contact_forces
        # For haptics: direction from contacted DOF centroid to tip
        # approximates the outward surface normal. Magnitude from total force.
        contacted_centroid = pos[mask].mean(axis=0)
        outward = tip - contacted_centroid
        outward_norm = np.linalg.norm(outward)
        if outward_norm > 0.01:
            outward /= outward_norm
        total_mag = np.linalg.norm(contact_forces.sum(axis=0))
        self.last_reaction = outward * total_mag

    def addDForce(self, params, dforces, dx):
        if self.tip_pos is None:
            return
        kfactor = -params["kFactor"]
        tip = np.array(self.tip_pos, dtype=np.float64)
        mstate = self.getContext().getObject("dofs")
        pos = np.array(mstate.position.value)
        dists = np.linalg.norm(pos - tip, axis=1)
        mask = (dists > 0.0) & (dists < INTERACTION_RADIUS_MM)
        if not np.any(mask):
            return
        dx_arr = np.array(dx.value)
        with dforces.writeable() as df:
            df[mask] += kfactor * CONTACT_STIFFNESS * dx_arr[mask]


# ---------------------------------------------------------------------------
# SOFA scene
# ---------------------------------------------------------------------------
def _build_scene(scale, translation):
    SofaRuntime.importPlugin("Sofa.Component")
    root = Sofa.Core.Node("root")
    root.gravity = [0.0, -9810.0, 0.0]
    root.dt = SIM_STEP_SEC
    root.addObject("RequiredPlugin", pluginName=REQUIRED_PLUGINS)
    root.addObject("DefaultAnimationLoop")
    root.addObject("VisualStyle", displayFlags="showBehaviorModels showCollisionModels")
    root.addObject("CollisionPipeline")
    root.addObject("BruteForceBroadPhase")
    root.addObject("BVHNarrowPhase")
    root.addObject("DiscreteIntersection")
    root.addObject("CollisionResponse", response="PenalityContactForceField")

    organ = root.addChild("organ")
    organ.addObject("EulerImplicitSolver", rayleighMass=0.1, rayleighStiffness=0.1)
    organ.addObject("CGLinearSolver", iterations=25, tolerance=1e-9, threshold=1e-9)

    if ORGAN_MESH_PATH and os.path.isfile(ORGAN_MESH_PATH):
        organ.addObject(
            "MeshGmshLoader", name="loader",
            filename=ORGAN_MESH_PATH,
            scale=scale, translation=translation.tolist(),
        )
        organ.addObject("TetrahedronSetTopologyContainer", src="@loader")
    else:
        half = np.array([40.0, 25.0, 20.0])
        organ.addObject(
            "RegularGridTopology", name="grid", n=[12, 8, 6],
            min=(ORGAN_CENTROID_MM - half).tolist(),
            max=(ORGAN_CENTROID_MM + half).tolist(),
        )
        organ.addObject("TetrahedronSetTopologyContainer", name="topo")
        organ.addObject("TetrahedronSetTopologyModifier")
        organ.addObject("Hexa2TetraTopologicalMapping", input="@grid", output="@topo")

    organ.addObject("MechanicalObject", name="dofs", template="Vec3d")
    organ.addObject("UniformMass", totalMass=0.1)
    organ.addObject(
        "TetrahedronFEMForceField",
        youngModulus=8.0, poissonRatio=0.49, method="large",
    )
    # Anchor the bottom face so the organ sits like tissue on a table.
    # Deformation is local (not beam-bending from a side anchor).
    anchor_box = [
        ORGAN_CENTROID_MM[0] - 50.0, ORGAN_CENTROID_MM[1] - 30.0, ORGAN_CENTROID_MM[2] - 25.0,
        ORGAN_CENTROID_MM[0] + 50.0, ORGAN_CENTROID_MM[1] + 30.0, ORGAN_CENTROID_MM[2] - 15.0,
    ]
    organ.addObject("BoxROI", name="anchor", box=anchor_box, drawBoxes=True)
    organ.addObject("FixedProjectiveConstraint", indices="@anchor.indices")
    # Custom repulsive force field driven by the tip position.
    tip_ff = organ.addObject(TipRepulsionForceField(name="tipForce"))

    # Motion target — driven by the ROS TF tip pose each frame.
    target = root.addChild("motion_target")
    target.addObject(
        "MechanicalObject", name="tip", template="Rigid3d",
        position=ORGAN_CENTROID_MM.tolist() + [0.0, 0.0, 0.0, 1.0],
    )

    Sofa.Simulation.init(root)
    return root, organ, target, tip_ff


# ---------------------------------------------------------------------------
# ROS TF -> SOFA bridge (no coordinate transform — SOFA world = Slicer world)
# ---------------------------------------------------------------------------
def _read_tip_pose():
    """Read the tip pose from the SlicerROS2 TF lookup node.

    Returns [x, y, z, qx, qy, qz, qw] (Rigid3d) or None."""
    node = slicer.mrmlScene.GetFirstNodeByName(TF_NODE_NAME)
    if node is None:
        return None
    mat = slicer.util.arrayFromTransformMatrix(node, toWorld=True)
    t = mat[0:3, 3]
    r = mat[0:3, 0:3]
    # Rotation matrix -> quaternion via VTK angle-axis.
    m4 = vtk.vtkMatrix4x4()
    for i in range(3):
        for j in range(3):
            m4.SetElement(i, j, float(r[i, j]))
    tr = vtk.vtkTransform()
    tr.SetMatrix(m4)
    wxyz = [0.0, 0.0, 0.0, 0.0]
    tr.GetOrientationWXYZ(wxyz)
    angle = np.deg2rad(wxyz[0])
    axis = np.array(wxyz[1:])
    axis = axis / (np.linalg.norm(axis) + 1e-12)
    half = 0.5 * angle
    qx, qy, qz = axis * np.sin(half)
    qw = np.cos(half)
    return [float(t[0]), float(t[1]), float(t[2]),
            float(qx), float(qy), float(qz), float(qw)]


# ---------------------------------------------------------------------------
# Main demo class
# ---------------------------------------------------------------------------
class SofaRosDemo:
    def __init__(self):
        scale, translation = _rough_registration(ORGAN_MESH_PATH)
        self.root, self.organ, self.target, self.tip_ff = _build_scene(scale, translation)
        self.model_node = self._make_model_node()
        self._surface_tris = None
        self._tip_logged = False
        self._haptic = HapticWriter() if HAPTICS_ENABLED else None
        self._prev_tip = None

        print("")
        print("=" * 60)
        print("[sofa-ros-demo] Load the robot via the SlicerROS2 module:")
        print("  1. Switch to the 'ROS2' module in Slicer")
        print("  2. Click 'Add robot'")
        print("  3. The Omni Touch should appear and track the stylus")
        print("")
        print("  Organ at {} mm (set ORGAN_POS=x,y,z to adjust)".format(
            ORGAN_CENTROID_MM.tolist()))
        print("=" * 60)
        print("")

        self.timer = qt.QTimer()
        self.timer.timeout.connect(self._step)
        self.timer.start(int(SIM_STEP_SEC * 1000))

    def _make_model_node(self):
        node = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLModelNode", "SOFA_Organ")
        node.CreateDefaultDisplayNodes()
        dn = node.GetDisplayNode()
        dn.SetColor(0.9, 0.3, 0.3)
        dn.SetOpacity(0.8)
        node.SetAndObservePolyData(vtk.vtkPolyData())
        return node

    def _extract_surface_tris(self):
        try:
            topo = self.organ.getObject("TetrahedronSetTopologyContainer")
            if topo is None:
                topo = self.organ.getObject("topo")
            if topo is None:
                return None
            tetras = np.array(topo.tetrahedra.value)
        except Exception:
            return None
        if tetras.size == 0:
            return None
        faces = {}
        for tet in tetras:
            i0, i1, i2, i3 = int(tet[0]), int(tet[1]), int(tet[2]), int(tet[3])
            for tri in [(i0, i2, i1), (i0, i1, i3), (i0, i3, i2), (i1, i2, i3)]:
                key = tuple(sorted(tri))
                if key in faces:
                    del faces[key]
                else:
                    faces[key] = tri
        return list(faces.values())

    def _step(self):
        pose = _read_tip_pose()
        if pose is not None:
            if not self._tip_logged:
                print("[sofa-ros-demo] tip pose received: {:.1f}, {:.1f}, {:.1f}".format(
                    pose[0], pose[1], pose[2]))
                self._tip_logged = True
            self.target.tip.position = [pose]
            self.tip_ff.tip_pos = pose[:3]
        else:
            self.tip_ff.tip_pos = None
        Sofa.Simulation.animate(self.root, self.root.dt.value)
        # Haptic feedback: transform reaction force from world frame
        # to the tip frame (which is what servo_cf expects).
        if self._haptic is not None and pose is not None:
            reaction = self.tip_ff.last_reaction
            contact_mag = np.linalg.norm(reaction)
            if contact_mag > 0.01:
                # Get the tip rotation from the TF transform.
                tip_rot = self._get_tip_rotation()
                # Clamp magnitude.
                f_world = reaction * min(contact_mag, 200.0) / contact_mag * HAPTIC_SCALE
                # Transform: f_tip = R^T @ f_world
                f_tip = tip_rot.T @ f_world
                self._haptic.publish_force(f_tip[0], f_tip[1], f_tip[2])
            else:
                self._haptic.zero()
        self._push_mesh_to_slicer()

    def _get_tip_rotation(self):
        """Get the 3x3 rotation matrix of the tip frame in world coords."""
        node = slicer.mrmlScene.GetFirstNodeByName(TF_NODE_NAME)
        if node is None:
            return np.eye(3)
        mat = slicer.util.arrayFromTransformMatrix(node, toWorld=True)
        return mat[0:3, 0:3]

    def _push_mesh_to_slicer(self):
        dofs = np.array(self.organ.dofs.position.value)
        if dofs.size == 0:
            return
        poly = self.model_node.GetPolyData()
        pts = poly.GetPoints()
        rebuild = pts is None or pts.GetNumberOfPoints() != dofs.shape[0]
        if rebuild:
            pts = vtk.vtkPoints()
            pts.SetNumberOfPoints(dofs.shape[0])
            poly.SetPoints(pts)
        # No coordinate transform — SOFA world = Slicer world.
        for i, p in enumerate(dofs):
            pts.SetPoint(i, float(p[0]), float(p[1]), float(p[2]))
        if rebuild and self._surface_tris is None:
            self._surface_tris = self._extract_surface_tris()
        if rebuild and self._surface_tris is not None:
            polys = vtk.vtkCellArray()
            for tri in self._surface_tris:
                polys.InsertNextCell(3)
                for idx in tri:
                    polys.InsertCellPoint(idx)
            poly.SetPolys(polys)
        pts.Modified()
        poly.Modified()
        self.model_node.Modified()


slicer.modules.sofa_ros_demo = SofaRosDemo()
