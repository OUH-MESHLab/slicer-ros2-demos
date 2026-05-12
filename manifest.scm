;; Guix manifest for the SlicerROS2 + 3D Systems Touch demo.
;; Provides Slicer, ROS 2 Jazzy, the sensable_phantom driver, and the
;; OpenHaptics SDK in a single profile.
;;
;; For non-NVIDIA systems, use manifest-mesa.scm instead.
(specifications->manifest
 '("ros-jazzy-touch"   ; ROS 2 Jazzy + Slicer + Touch haptic device stack
   "nvda"))            ; NVIDIA userspace driver (for GL)
