# Desktop Pixel Pet demo

Draft for approval. Suggested format is 60–75 seconds, 1920 × 1080 at 30 fps, with brief on-screen explanations, original music and sound effects. No narration or paid media planned.

## A · From a photo to a desktop pet — recommended

Follow one pug photo through the Windows app so viewers can connect a familiar face to the little dog they see responding to a hand. The camera stays close enough to read the controls, then pulls back to show where the pet lives while someone works.

**First two seconds** — A hand waves in the preview. The pixel dog tilts its head, and the frame holds just long enough to catch the response.

**Flow** — Wave → choose a photo → match the coat → choose a pet → turn on the camera → play → turn off the camera → nap.

| Time | What happens on screen | Suggested text |
| --- | --- | --- |
| 0–5s | Open on the wave and head tilt. Match the dog's face to the project's pug photo. | How did this photo become a desktop pet? |
| 5–13s | Return to the default cat walking above the Windows taskbar. Right-click it, choose Customize from photo, then Choose photo. Briefly show the snapshot option. | Desktop Pixel Pet |
| 13–23s | Follow the pug photo through an explanatory cutaway. Show the animal mask, coat colours and breed suggestion. Condense the processing wait with a visible time cut. | BiRefNet Lite isolates the pet • SqueezeNet suggests a breed |
| 23–30s | Compare the two recoloured previews. Choose Dog, click Use this pet and watch it walk across the taskbar. | Choose the look you prefer |
| 30–41s | Click the dog to open the mirrored preview. Follow a pointing finger, briefly revealing the hand landmarks and the white tracking ring turning green as the gesture is accepted. | MediaPipe tracks 21 hand points • A Random Forest recognises the pose |
| 41–55s | Keep the hand and pet together. Stroke with a moving palm, pinch nearby to lift, then release. Hold a fist to drop a bowl and let the dog reach it. | Stroke • Pick up • Feed |
| 55–63s | Cut from a thumbs-up and the dog's roll to a peace sign and dance. Repeat the opening wave, now with the full preview visible. | Thumbs up for a trick • Wave to greet |
| 63–70s | Click Turn camera off. Return to the desktop as work resumes. A time cut shows the dog settling down beside the taskbar. | Camera off. Still keeping you company. |

**Look** — Use the real Windows controls, sharp sprite pixels, clean sans-serif type and the preview's green tracking ring. Label explanatory overlays as illustrations.

**Sound** — A light plucked melody follows the dog's steps. Pair the bowl with a tiny clink, the trick with a quick musical turn and the nap with a quiet final note.

## B · How does it know you waved?

A technical walkthrough traces a hand movement through the recognition pipeline. A second example takes a photo through segmentation and coat matching, then brings both systems together in the same dog.

**First two seconds** — A moving palm pauses halfway through a wave. The 21 tracked hand points appear over it.

**Flow** — Hand → landmarks → pose prediction → sideways movement → greeting → photo mask → recoloured sprite → camera-off behaviour.

**Look** — A single magnified camera view gradually gains explanatory annotations, then collapses back into the project's dark green preview. Use large plain labels near the details they explain.

**Sound** — A quiet electronic pulse accompanies tracking. A two-note cue marks each accepted action and returns as the dog's greeting.

## C · A workday at paw height

Tell a short story from the pet's level, with the taskbar as the horizon. The viewer sees the owner personalise the pet, check in during a break and return to work while the dog settles down.

**First two seconds** — A pixel cat pads along the lower edge of an open document. The cursor catches up and right-clicks beside its ear.

**Flow** — Morning work → choose a photo → dog arrives → lunch break → feed and play → camera off → evening nap.

**Look** — Follow the pet in a continuous sideways tracking shot. Match cuts between the taskbar, the bottom of the photo dialog and the preview keep the paws at the same height. Use the desktop clock to show time passing.

**Sound** — Keyboard taps set the rhythm, playful music comes in for the break, and the last sound is a quiet yawn.

## Footage plan

Use the project's pug example, cat and dog sprite sheets, and app controls. I found no recorded hand-gesture clip in the project assets or work folder. The proposed fallback is a clearly labelled gesture simulation using the pet's actual animation logic. Use a real screen recording instead if supplied. Photo and hand processing happen locally. Any cutaway explaining a model is an editorial graphic outside the app interface.
