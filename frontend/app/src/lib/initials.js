export function initialsOf(item) {
  return (item?.sender_name || item?.sender_email || '?')
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map((word) => word[0])
    .join('')
    .toLocaleUpperCase('tr-TR');
}
