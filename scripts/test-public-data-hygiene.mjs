/** Dữ liệu được deploy (GitHub Pages) không chứa đường dẫn máy cá nhân hay tên file ngân hàng đề gốc. */
import assert from 'assert';
import { execFileSync } from 'child_process';
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const files = execFileSync('git', ['ls-files', '*.json', '*.html', '*.js', '*.css', '*.webmanifest'], { cwd: ROOT, encoding: 'utf8' })
  .split('\n').filter(Boolean).filter(f => !f.startsWith('scripts/') && !f.startsWith('_work/'));
const BANNED = [
  [/\/Users\/[^/\s"']+/, 'đường dẫn macOS'],
  [/\/home\/[a-z][^/\s"']*/, 'đường dẫn Linux'],
  [/[A-Za-z]:\\\\Users\\\\/, 'đường dẫn Windows'],
  [/occurrences\.json|priority_vocab\.csv|priority_study\.json/, 'tên file dữ liệu phân tích gốc'],
];
const hits = [];
for (const file of files) {
  const text = fs.readFileSync(path.join(ROOT, file), 'utf8');
  for (const [re, label] of BANNED) if (re.test(text)) hits.push(`${file}: ${label}`);
}
assert.deepEqual(hits, [], hits.join('\n'));
console.log(`test-public-data-hygiene PASS (${files.length} files)`);
