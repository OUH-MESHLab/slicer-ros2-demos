;; Guix manifest for both demos in this repo:
;;   - demos/touch  (bare SlicerROS2 + Touch)
;;   - demos/sofa   (SlicerSOFA + SlicerROS2 organ-deformation)
;;
;; For non-NVIDIA systems, use manifest-mesa.scm instead.
(specifications->manifest
 '("ros-jazzy-touch"   ; ROS 2 Jazzy + Slicer + Touch haptic device stack
   "slicer-sofa"       ; SlicerSOFA (SOFA Framework integration)
   "nvda"))            ; NVIDIA userspace driver (for GL)
