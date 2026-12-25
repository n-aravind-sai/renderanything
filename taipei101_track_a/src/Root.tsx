import React from "react";
import { Composition } from "remotion";
import { Taipei101Short, TAIPEI_FRAMES } from "./videos/taipei101/Taipei101Short";

export const RemotionRoot: React.FC = () => (
  <Composition
    id="Taipei101Short"
    component={Taipei101Short}
    durationInFrames={TAIPEI_FRAMES}
    fps={30}
    width={1080}
    height={1920}
  />
);
