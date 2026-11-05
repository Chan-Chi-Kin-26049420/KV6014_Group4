const MAX_LENGTH = 4000;

const TOTAL = /\b(sub ?total|total|balance due|amount due|to pay)\b/i;

const NOT_ITEMS = [
  /\b(visa|mastercard|amex|maestro|debit|credit|card|contactless|auth|aid|pan|merchant|terminal|cashier|operator|till|vat|tax|cash|change|clubcard|nectar|points|refund|thank|tel|phone|receipt|invoice|served)\b/i,
  /[*xX#]{4}/,
  /www\.|@|\.com\b|\.co\.uk\b/i,
  /\b0\d{3,4}\s?\d{3}\s?\d{3,4}\b/,
  /\b[A-Z]{1,2}\d[A-Z\d]?\s+\d[A-Z]{2}\b/i,
  /\b\d{1,2}[/.-]\d{1,2}[/.-]\d{2,4}\b/,
  /\b\d{1,2}:\d{2}\b/
];

const PRICE = /(^|\s)-?£?\d+[.,]\d{2}(\s+[A-Z*]|\*)?(?=\s|$)/g;

export function receiptText(lines) {

  const kept = [];
  let length = 0;

  for (const row of receiptRows(lines)) {

    if (TOTAL.test(row)) {
      break;
    }

    // Remove sensitive details
    if (NOT_ITEMS.some(pattern => pattern.test(row))) {
      continue;
    }

    const item = row.replace(PRICE, " ").replace(/\s+/g, " ").trim();

    if (!/[a-z]/i.test(item) || length + item.length + 1 > MAX_LENGTH) {
      continue;
    }

    kept.push(item);
    length += item.length + 1;

  }

  return kept.join("\n");

}

// Lines at the same height make one row, read left to right, so a name and its amount stay together
function receiptRows(lines) {

  const sorted = lines
    .filter(line => line.text.trim())
    .map(line => ({ ...line, middle: (line.top + line.bottom) / 2, height: line.bottom - line.top }))
    .sort((first, second) => first.middle - second.middle);

  const rows = [];

  for (const line of sorted) {

    const row = rows.at(-1);

    if (row && Math.abs(line.middle - row.middle) < Math.max(row.height, line.height) / 2) {
      row.lines.push(line);
    } else {
      rows.push({ middle: line.middle, height: line.height, lines: [line] });
    }

  }

  return rows.map(row => row.lines
    .sort((first, second) => first.left - second.left)
    .map(line => line.text.trim())
    .join(" "));

}
