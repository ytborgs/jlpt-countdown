#!/usr/bin/env node
/** Fail if study module graph / HTML / SW release ids diverge. */
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const releaseSource = fs.readFileSync(path.join(ROOT, 'release.js'), 'utf8');
const releaseMatch = releaseSource.match(/export const RELEASE = '(\d+)'/);
if (!releaseMatch) {
  console.error('check-asset-versions FAIL: cannot parse RELEASE');
  process.exit(1);
}
const RELEASE = releaseMatch[1];
const errors = [];

const read = rel => fs.readFileSync(path.join(ROOT, rel), 'utf8');

const studyFiles = [
  'exam-quiz-summary.js',
  'exam-quiz-summary-render.js',
  'exam-vocab-day-2.js',
  'exam-kanji-day-1-list.js',
  'exam-synonym-day-3.js',
  'exam-final-review.js',
  'exam-final-review-sync.js',
  'study.js',
  'study-render.js',
  'study-flash.js',
  'study-storage.js',
  'mock.js',
  'mock-core.js',
  'mock-render.js',
  'mock-listening.js',
  'grammar-75.js',
];
for (const file of studyFiles) {
  const text = read(file);
  const imports = [...text.matchAll(/from\s+'(\.\/[^']+)'/g)].map(match => match[1]);
  for (const spec of imports) {
    if (!spec.includes('?v=')) {
      errors.push(`${file}: unversioned import ${spec}`);
      continue;
    }
    const dedicatedSummaryRenderer=file==='exam-quiz-summary.js' && spec===`./exam-quiz-summary-render.js?v=${RELEASE}-summary-quiz-6`;
    if (!dedicatedSummaryRenderer && !spec.endsWith(`?v=${RELEASE}`)) {
      errors.push(`${file}: import ${spec} does not use RELEASE=${RELEASE}`);
    }
    const base = spec.split('?')[0].replace(/^\.\//, '');
    if (!fs.existsSync(path.join(ROOT, base))) {
      errors.push(`${file}: missing file for ${spec}`);
    }
  }
}

const html = read('study.html');
if (!html.includes(`study.js?v=${RELEASE}`)) errors.push(`study.html missing study.js?v=${RELEASE}`);
if (!html.includes(`study.css?v=${RELEASE}`)) errors.push(`study.html missing study.css?v=${RELEASE}`);
if (!html.includes(`release: '${RELEASE}'`)) errors.push('study.html boot release mismatch');

const sw = read('sw.js');
for (const file of ['index.html', 'settings.html', 'profile.html', 'grammar.html', 'study.html', 'exam-kanji-day-1.html', 'exam-kanji-day-1-list.html', 'exam-vocab-day-2.html', 'exam-vocab-day-2-quiz.html', 'exam-synonym-day-3.html', 'exam-usage-day-3.html', 'exam-synonym-day-3-quiz.html', 'mock.html', 'mock-listening.html', 'grammar-75.html']) {
  const page = read(file);
  for (const asset of ['theme.js', 'theme.css']) {
    if (!page.includes(`${asset}?v=${RELEASE}`)) errors.push(`${file}: theme release mismatch for ${asset}`);
  }
}
for (const asset of ['theme.js', 'theme.css', 'settings.css']) {
  if (!sw.includes(`${asset}?v=\${RELEASE}`)) errors.push(`sw.js missing versioned ${asset}`);
}
if (!sw.includes(`const RELEASE = '${RELEASE}'`)) errors.push('sw.js RELEASE mismatch');
for (const page of ['mock.html', 'mock-listening.html']) {
  const text = read(page);
  for (const asset of ['mock.css', page === 'mock.html' ? 'mock.js' : 'mock-listening.js']) {
    if (!text.includes(`${asset}?v=${RELEASE}`)) errors.push(`${page}: ${asset} release mismatch`);
    if (!sw.includes(`${asset}?v=\${RELEASE}`)) errors.push(`sw.js missing versioned ${asset}`);
  }
}
{
  const page = read('grammar-75.html');
  for (const asset of ['grammar-75.css', 'grammar-75.js', 'mock.css']) {
    if (!page.includes(`${asset}?v=${RELEASE}`)) errors.push(`grammar-75.html: ${asset} release mismatch`);
  }
  for (const asset of ['grammar-75.css', 'grammar-75.js', 'study-data/grammar-75-crosscheck.json']) {
    if (!sw.includes(`${asset}?v=\${RELEASE}`)) errors.push(`sw.js missing versioned ${asset}`);
  }
}
for (const file of ['mock-core.js', 'mock-render.js']) {
  if (!sw.includes(`${file}?v=\${RELEASE}`)) errors.push(`sw.js missing versioned ${file}`);
}
for (const name of ['study.js', 'study-render.js', 'study-storage.js', 'study-session.js', 'study-flash.js', 'grammar.js']) {
  if (!sw.includes(`${name}?v=\${RELEASE}`) && !sw.includes(`${name}?v=${RELEASE}`)) {
    errors.push(`sw.js ASSETS missing versioned ${name}`);
  }
}
if (!sw.includes('collections.json?v=${RELEASE}') && !sw.includes(`collections.json?v=${RELEASE}`)) {
  errors.push('sw.js ASSETS missing versioned collections.json');
}
if (/skipWaiting\(\)/.test(sw) && !/SKIP_WAITING/.test(sw)) {
  errors.push('sw.js still auto skipWaiting without message gate');
}
const installBlock = sw.match(/addEventListener\(\s*'install'\s*,[\s\S]*?\n\}\);/);
if (installBlock && /skipWaiting\(\)/.test(installBlock[0])) {
  errors.push('sw.js install handler must not call skipWaiting()');
}

const register = read('register-sw.js');
if (!register.includes('SKIP_WAITING')) errors.push('register-sw.js missing SKIP_WAITING flow');
if (!register.includes('jlpt-sw-update')) errors.push('register-sw.js missing update banner');

// Review CSS must have a fresh, release-scoped URL in both HTML and precache.
for (const name of ['exam-vocab-day-2', 'exam-synonym-day-3']) {
  const asset = `${name}.css?v=${RELEASE}-plain-2`;
  if (!read(`${name}.html`).includes(asset)) errors.push(`${name}: review CSS version mismatch`);
  if (!sw.includes(`${name}.css?v=${RELEASE}-plain-2`) && !sw.includes(`${name}.css?v=\${RELEASE}-plain-2`)) {
    errors.push(`sw.js missing versioned ${name} CSS`);
  }
}

for (const pageName of ['exam-kanji-day-1-list', 'exam-kanji-day-1', 'exam-vocab-day-2', 'exam-vocab-day-2-quiz', 'exam-synonym-day-3', 'exam-synonym-day-3-quiz', 'exam-usage-day-3', 'exam-final-review']) {
  for (const ext of ['css', 'js']) {
    const asset = `exam-review-header.${ext}?v=${RELEASE}-compact-1`;
    if (!read(`${pageName}.html`).includes(asset)) errors.push(`${pageName}: missing compact header ${ext}`);
    if (!sw.includes(`exam-review-header.${ext}?v=\${RELEASE}-compact-1`)) errors.push(`sw.js missing compact header ${ext}`);
  }
}

for (const page of ['exam-kanji-day-1-list.html', 'exam-vocab-day-2.html', 'exam-synonym-day-3.html', 'study.html']) {
  for (const ext of ['js', 'css']) {
    const asset = `exam-summary-view.${ext}?v=${RELEASE}-summary-4`;
    if (!read(page).includes(asset)) errors.push(`${page}: missing summary view ${ext}`);
    if (!sw.includes(`exam-summary-view.${ext}?v=\${RELEASE}-summary-4`)) errors.push(`sw.js missing summary view ${ext}`);
  }
}

for (const asset of ['exam-quiz-summary.js','exam-quiz-summary.css']) {
  if (!read('exam-quiz-summary.html').includes(`${asset}?v=${RELEASE}-summary-quiz-6`)) errors.push('quiz summary asset mismatch: '+asset);
  if (!sw.includes(`${asset}?v=\${RELEASE}-summary-quiz-6`)) errors.push('quiz summary precache missing: '+asset);
}
if (!read('exam-quiz-summary.js').includes(`exam-quiz-summary-render.js?v=${RELEASE}-summary-quiz-6`)) errors.push('quiz summary renderer must use fresh dedicated module URL');
if (!sw.includes('exam-quiz-summary-render.js?v=\${RELEASE}-summary-quiz-6')) errors.push('quiz summary renderer missing in precache');
if (!read('exam-prep.html').includes(`exam-quiz-summary-catalog.css?v=${RELEASE}-summary-quiz-6`)) errors.push('quiz summary catalog CSS missing');

if (errors.length) {
  console.error('check-asset-versions FAIL:', errors.length);
  for (const line of errors) console.error(' -', line);
  process.exit(1);
}
console.log('check-asset-versions PASS: RELEASE', RELEASE);

