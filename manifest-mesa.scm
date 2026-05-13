;; Guix manifest for systems without NVIDIA GPU (uses Mesa software/Intel/AMD).
(specifications->manifest
 '("ros-jazzy-touch"   ; ROS 2 Jazzy + Slicer + Touch haptic device stack
   "slicer-sofa"))     ; SlicerSOFA (SOFA Framework integration)
