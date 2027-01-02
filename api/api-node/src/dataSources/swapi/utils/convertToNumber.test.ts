import convertToNumber from './convertToNumber.js';

describe('convertToNumber', () => {
  test.each([
    ['120', 120],
    ['1.5', 1.5],
    ['1,600', 1600],
    ['1,000,000', 1000000],
    ['unknown', null],
    ['n/a', null],
  ])('converts %s to %s', (val, expected) => {
    expect(convertToNumber(val)).toBe(expected);
  });
});
