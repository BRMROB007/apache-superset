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

/**
 * Regression test for GHSA-55h3-fm53-wq99 false positive (GitHub issue #6).
 *
 * The in-tree i18n-strings ESLint plugin must use a scoped package name
 * so that npm-audit does not confuse it with the malicious registry
 * package of the same unscoped name.
 */

import * as fs from 'fs';
import * as path from 'path';

const SCOPED_PREFIX = '@superset-ui/';

test('in-tree plugin package.json uses a scoped name to avoid GHSA-55h3-fm53-wq99 false positive', () => {
  const pluginPkg = JSON.parse(
    fs.readFileSync(path.resolve(__dirname, 'package.json'), 'utf-8'),
  );
  expect(pluginPkg.name).toBe('@superset-ui/eslint-plugin-i18n-strings');
  expect(pluginPkg.name.startsWith(SCOPED_PREFIX)).toBe(true);
});

test('superset-frontend/package.json references the scoped plugin name', () => {
  const rootPkg = JSON.parse(
    fs.readFileSync(path.resolve(__dirname, '../../package.json'), 'utf-8'),
  );
  const deps = { ...rootPkg.dependencies, ...rootPkg.devDependencies };

  // The scoped name must be present
  expect(deps['@superset-ui/eslint-plugin-i18n-strings']).toBeDefined();
  // The unscoped name must NOT be present (it would trigger the advisory)
  expect(deps['eslint-plugin-i18n-strings']).toBeUndefined();
});

test('eslint configs reference the scoped plugin, not the unscoped name', () => {
  const eslintrc = fs.readFileSync(
    path.resolve(__dirname, '../../.eslintrc.js'),
    'utf-8',
  );
  const eslintrcMinimal = fs.readFileSync(
    path.resolve(__dirname, '../../.eslintrc.minimal.js'),
    'utf-8',
  );

  for (const content of [eslintrc, eslintrcMinimal]) {
    expect(content).toContain('@superset-ui/i18n-strings');
    // Verify no unscoped 'i18n-strings' plugin references remain.
    // Match the exact unscoped form in plugin arrays and rule keys,
    // excluding occurrences that are part of the scoped name.
    const unscopedPattern = /(?<!@superset-ui\/)i18n-strings/;
    expect(unscopedPattern.test(content)).toBe(false);
  }
});
