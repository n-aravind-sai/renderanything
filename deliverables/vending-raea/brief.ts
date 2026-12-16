import { brief } from "raea/brief";
import { plan } from "raea/task";

export default brief({
  title: "Why This Vending Machine Gives the Bag One More Push",
  audience: "Motion LAB viewers watching Shorts on a phone.",
  believe: "The tray sensor can send the coil another short push when the bag hangs on the shelf.",
  mode: ["explain"],
  voice: "Use the exact approved Motion LAB recording.",
  look: "Vibrant Raea cel shading. Cyan steel coil, orange bag, gold shelf mark, lime infrared illustration, and dark blue chute.",
  deliverables: [{ name: "Vending Machine Cel Revision", composition: "compositions/vending.tsx" }],
  plan: plan({
    title: "Vending machine picture revision",
    tasks: [
      { id: "t-vendcel1", title: "Show the coil contact and interrupted sensor beam in a moving phone-size proof.", keyword: "DONE",
        notes: ["The moving phone-size check passed. See out/picture-review.json."] },
      { id: "t-vendcel2", title: "Render and verify the 33-second cel-shaded master with the approved mix.", keyword: "DONE",
        notes: ["The 1080 × 1920 master passed full decode, phone-size picture checks, and audio bitstream comparison. The Shorts check reported brief caption phrases at the approved narration pace."] },
    ],
  }),
});
