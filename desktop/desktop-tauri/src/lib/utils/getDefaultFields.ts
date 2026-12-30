import type { Field, Topic } from '$lib/types/flightLog';

const PREFERRED_FIELDS: Field[] = [
  { topicName: 'vehicle_local_position', fieldName: 'z' },
  { topicName: 'battery_status', fieldName: 'voltage_v' },
  { topicName: 'sensor_combined', fieldName: 'accelerometer_m_s2[2]' },
  { topicName: 'actuator_outputs', fieldName: 'output[0]' },
];

const getDefaultFields = (topics: Topic[]): Field[] =>
  PREFERRED_FIELDS.filter(({ topicName, fieldName }) =>
    topics.some((topic) => topic.name === topicName && topic.fieldNames.includes(fieldName)),
  );

export default getDefaultFields;
