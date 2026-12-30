export type Topic = {
  name: string;
  sampleCount: number;
  fieldNames: string[];
};

export type FlightLogSummary = {
  fileName: string;
  durationSeconds: number;
  sampleCount: number;
  isIncomplete: boolean;
  topics: Topic[];
  skippedTopicNames: string[];
};

export type Field = {
  topicName: string;
  fieldName: string;
};

export type Series = {
  times: number[];
  values: number[];
};

export type TimeRange = {
  start: number;
  end: number;
};
