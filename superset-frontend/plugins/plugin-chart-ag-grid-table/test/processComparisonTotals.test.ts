/**
 * Licensed to the Apache Software Foundation (ASF) under one
 * or more contributor license agreements.  See the NOTICE file
 * distributed with this work for additional information
 * regarding copyright ownership.  The ASF licenses this file
 * to you under the Apache License, Version 2.0 (the
 * "License"); you may not use this file except in compliance
 * with the License.  You may obtain a copy of the License at
 *
 *   http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing,
 * software distributed under the License is distributed on an
 * "AS IS" BASIS, WITHOUT WARRANTIES OR CONDITIONS OF ANY
 * KIND, either express or implied.  See the License for the
 * specific language governing permissions and limitations
 * under the License.
 */
import { processComparisonTotals } from '../src/transformProps';

test('returns undefined when totals is undefined', () => {
  expect(processComparisonTotals('compare', undefined)).toBeUndefined();
});

test('preserves decimal metric values instead of truncating them', () => {
  const totals = [
    {
      revenue: 123.45,
      revenue__compare: 100.67,
    },
  ];
  const result = processComparisonTotals('compare', totals);
  expect(result).toBeDefined();
  expect(result!['Main revenue']).toBeCloseTo(123.45);
  expect(result!['# revenue']).toBeCloseTo(100.67);
});

test('accumulates decimal totals across multiple records', () => {
  const totals = [
    {
      revenue: 10.5,
      revenue__compare: 8.3,
    },
    {
      revenue: 20.7,
      revenue__compare: 15.9,
    },
  ];
  const result = processComparisonTotals('compare', totals);
  expect(result).toBeDefined();
  expect(result!['Main revenue']).toBeCloseTo(31.2);
  expect(result!['# revenue']).toBeCloseTo(24.2);
});

test('computes difference and percent difference correctly for decimals', () => {
  const totals = [
    {
      sales: 75.5,
      sales__compare: 50.25,
    },
  ];
  const result = processComparisonTotals('compare', totals);
  expect(result).toBeDefined();
  expect(result!['△ sales']).toBeCloseTo(75.5 - 50.25);
  expect(result!['% sales']).toBeCloseTo(
    (75.5 - 50.25) / Math.abs(50.25),
  );
});

test('handles integer values correctly (no regression)', () => {
  const totals = [
    {
      count: 100,
      count__compare: 80,
    },
  ];
  const result = processComparisonTotals('compare', totals);
  expect(result).toBeDefined();
  expect(result!['Main count']).toBe(100);
  expect(result!['# count']).toBe(80);
  expect(result!['△ count']).toBe(20);
});
