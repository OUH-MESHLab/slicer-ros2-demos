;; Pinned channel set for reproducible builds of the Touch demo.
;;
;; - guix / nonguix pins match ~/src/sofa-ros-haptic-demo (known-working
;;   on the current Guix System host; the newer pins from guix-systole's
;;   own channels-lock hit `make-custom-binary-output-port: unbound
;;   variable` in the inferior's guix/status.scm).
;; - guix-systole / guix-xlibre pins are the freshest from guix-systole.
;; - systole-artwork is declared as a dependent channel by guix-systole's
;;   .guix-channel and is pinned here to keep the lock reproducible.
(list (channel
        (name 'guix)
        (url "https://git.guix.gnu.org/guix.git")
        (branch "master")
        (commit
          "6a483ed7c607b01003edb9cb118c9f89c9d457e9")
        (introduction
          (make-channel-introduction
            "9edb3f66fd807b096b48283debdcddccfea34bad"
            (openpgp-fingerprint
              "BBB0 2DDF 2CEA F6A8 0D1D  E643 A2A0 6DF2 A33A 54FA"))))
      (channel
        (name 'nonguix)
        (url "https://gitlab.com/nonguix/nonguix")
        (branch "master")
        (commit
          "f5338f63fce69622ce06f93fe02524967e1f30d4")
        (introduction
          (make-channel-introduction
            "897c1a470da759236cc11798f4e0a5f7d4d59fbc"
            (openpgp-fingerprint
              "2A39 3FFF 68F4 EF7A 3D29  12AF 6F51 20A0 22FB B2D5"))))
      (channel
        (name 'guix-xlibre)
        (url "https://codeberg.org/rafaelpalomar/guix-xlibre.git")
        (branch "master")
        (commit
          "87b281333e079e3da034b7e01132f392bed30e51"))
      (channel
        (name 'guix-systole)
        (url "https://github.com/systoleos/guix-systole")
        (branch "main")
        (commit
          "3b428109bf9bbad116443bc5664dae3533d2ac4f"))
      (channel
        (name 'systole-artwork)
        (url "https://github.com/systoleos/guix-systole-artwork")
        (branch "main")
        (commit
          "26e4f71bf518a03c646d42d7c65ec8529f3c63a6")))
