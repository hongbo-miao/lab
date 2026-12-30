import getDefaultFields from '$lib/utils/getDefaultFields';

describe('getDefaultFields', () => {
  test('pick only the fields that the log has', () => {
    const topics = [
      { name: 'vehicle_local_position', sampleCount: 1, fieldNames: ['x', 'y', 'z'] },
      { name: 'battery_status', sampleCount: 1, fieldNames: ['current_a'] },
    ];
    expect(getDefaultFields(topics)).toEqual([{ topicName: 'vehicle_local_position', fieldName: 'z' }]);
  });
});
