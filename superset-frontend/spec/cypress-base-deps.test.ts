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
import fs from 'fs';
import path from 'path';

const cypressPackageJson = JSON.parse(
  fs.readFileSync(
    path.resolve(__dirname, '../cypress-base/package.json'),
    'utf-8',
  ),
);

test('cypress-base does not depend on @superset-ui/core (d3-color ReDoS)', () => {
  const deps = cypressPackageJson.dependencies || {};
  const devDeps = cypressPackageJson.devDependencies || {};
  expect(deps).not.toHaveProperty('@superset-ui/core');
  expect(devDeps).not.toHaveProperty('@superset-ui/core');
});

test('cypress-base npm audit reports zero vulnerabilities', () => {
  const result = require('child_process').execSync('npm audit --json', {
    cwd: path.resolve(__dirname, '../cypress-base'),
    encoding: 'utf-8',
  });
  const audit = JSON.parse(result);
  expect(audit.metadata.vulnerabilities.total).toBe(0);
});
