import React from "react";
import { Composition, registerRoot } from "remotion";
import { MASTER_VIDEO } from "@winplaybox-yt/video-core/core";
import {
  StoryDioramaComposition, StoryDioramaSchema, storyDioramaDuration, type StoryDiorama, withNarrationDurations,
} from "@winplaybox-yt/style-divine-painted";
import { CHANNELS } from "./channel";

const short = CHANNELS["kaun-hoon-main"].resolve(1);
const Root: React.FC = () => (
  <Composition id="EpicBharatSaga" component={StoryDioramaComposition} schema={StoryDioramaSchema}
    width={MASTER_VIDEO.width} height={MASTER_VIDEO.height} fps={MASTER_VIDEO.fps}
    durationInFrames={storyDioramaDuration(short)} defaultProps={short}
    calculateMetadata={async ({ props }: { props: StoryDiorama }) => {
      const timed = await withNarrationDurations(props);
      return { durationInFrames: storyDioramaDuration(timed), props: timed };
    }} />
);
registerRoot(Root);
