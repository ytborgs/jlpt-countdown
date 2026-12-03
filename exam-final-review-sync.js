/**
 * Đồng bộ "Đã nhớ" hai chiều giữa Tổng ôn và Ngày 1–3.
 * Mục có sync_targets: trạng thái lấy từ các trang Ngày 1–3 (đánh dấu ở đâu cũng thấy ở đây).
 * Mục không có mapping chính xác: dùng khóa riêng của Tổng ôn.
 * Không ghi gì khi chỉ đọc; khóa cũ trong localStorage được giữ nguyên.
 */
export function parseSyncTargets(raw) {
  try {
    const list = JSON.parse(raw || '[]');
    return Array.isArray(list) ? list.filter(t => t && typeof t.topic === 'string' && typeof t.entry === 'string' && t.topic && t.entry) : [];
  } catch {
    return [];
  }
}

export function isEntryKnown(knownAll, topicId, entryId, targets) {
  const all = knownAll && typeof knownAll === 'object' ? knownAll : {};
  if (targets.length) return targets.some(t => all[t.topic]?.[t.entry] === true);
  return all[topicId]?.[entryId] === true;
}

export function setEntryKnown(patch, topicId, entryId, targets, on) {
  patch(topicId, entryId, on);
  for (const t of targets) patch(t.topic, t.entry, on);
}
