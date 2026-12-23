DESKTOP PIXEL PET FOR APPLE SILICON

Requires an M-series Mac with macOS 14 Sonoma or newer and about 2 GB free.
This is an experimental Mac port. It was assembled on Windows. The installer
runs model checks on the Mac. The app has no Apple Developer ID or notarization.

1. Extract the ZIP with Finder. Keep the installer beside the payload folder.
2. Double-click Install Desktop Pixel Pet.command. Terminal shows progress.
   If macOS blocks the installer, review the message in System Settings >
   Privacy & Security. Only approve software you trust. Managed Macs may
   require an administrator or a signed build.
3. The installer creates Desktop Pixel Pet.app in your home Applications
   folder and opens it. To reopen, use Finder > Go > Go to Folder and enter
   ~/Applications. The extracted installer folder can be discarded afterward.

The pet starts with its camera off. Click the pet or the cat in the menu bar
to access camera controls. Click Start camera in the pet window to begin. Allow camera access when prompted. Right-click either
for photo customization, species selection, or Quit. The camera preview has a
full-screen button. Escape returns to the window.

Point to lead, pinch to carry, stroke with a moving open palm, hold a fist to
feed, or show a peace sign to dance. Wave to greet. A green object near the
pet can also feed it. Photos and camera frames are processed locally.

The package includes Electron, Python, the project's original Random Forest,
MediaPipe and the photo model. No separate Python or Node install is needed.
If setup fails, keep the last error shown in Terminal for troubleshooting.

OpenCV reads the default webcam directly. The FPS display measures frames
processed by the trained recognizer. The percentage shows its current raw
prediction. The pet responds after the original stability filter accepts a
gesture. Preview refresh and animation may run at a different rate.

Photo processing uses bundled BiRefNet Lite offline. If it cannot produce a mask, the app uses OpenCV GrabCut. The preview identifies the method. Model: https://huggingface.co/onnx-community/BiRefNet_lite-ONNX/tree/de15b22ba131738a16dff04aab8bdf8dc32e3ac1 (full precision).
