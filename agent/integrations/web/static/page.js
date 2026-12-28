// What the other scripts share: building elements, and writing figures and dates.
//
// Everything from the API (questions, titles, query results) goes into the page as text, never as
// HTML. The one exception is the agent's Markdown, which blocks.js cleans first.

export const byId = (id) => document.getElementById(id);
export const token = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();

// el('p', { class: 'note' }, 'text', child) builds an element. Strings among the children become
// text nodes; null and false are skipped.
export function el(tag, attributes = {}, ...children) {
  const node = document.createElement(tag);
  for (const [name, value] of Object.entries(attributes)) {
    if (value == null || value === false) continue;
    if (name === 'class') node.className = value;
    else if (name.startsWith('on')) node.addEventListener(name.slice(2), value);
    else node.setAttribute(name, value === true ? '' : value);
  }
  fill(node, ...children);
  return node;
}

export function fill(node, ...children) {
  node.replaceChildren(...children.flat().filter((child) => child != null && child !== false));
}

// A line drawing on a grid of 24.
export function icon(path) {
  const drawing = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  drawing.setAttribute('viewBox', '0 0 24 24');
  drawing.setAttribute('aria-hidden', 'true');
  const line = document.createElementNS('http://www.w3.org/2000/svg', 'path');
  line.setAttribute('d', path);
  drawing.append(line);
  return drawing;
}

export const plural = (count, one, many = `${one}s`) => `${count.toLocaleString('en-US')} ${count === 1 ? one : many}`;

export function duration(milliseconds) {
  const seconds = Math.max(0, Math.round(milliseconds / 1000));
  return seconds < 60 ? `${seconds} s` : `${Math.floor(seconds / 60)} min ${seconds % 60} s`;
}

const DASH = '—';
const ISO_DATE = /^\d{4}-\d{2}(-\d{2})?/;
// Dates arrive as YYYY-MM-DD and mean that calendar day wherever the reader is, so they are read
// and printed as UTC.
const inUtc = (options) => new Intl.DateTimeFormat('en-GB', { ...options, timeZone: 'UTC' });
const day = inUtc({ day: 'numeric', month: 'short', year: 'numeric' });
const month = inUtc({ month: 'short', year: 'numeric' });
const asDate = (iso) => new Date(`${iso.slice(0, 10).padEnd(10, '-01')}T00:00:00Z`);

const digits = (least, most = least) => ({ minimumFractionDigits: least, maximumFractionDigits: most });
const number = (value, options) => Math.abs(value).toLocaleString('en-US', options);

// How each table format writes a value. `largest` is the largest in its column: the digits are
// chosen for the whole column, so that figures under each other line up.
const FORMATS = {
  // A result as it came. A rate such as 0.0812 would lose its point with two decimals.
  plain: (value, largest) => number(value, digits(0, largest < 1 ? 4 : 2)),
  integer: (value) => number(value, digits(0)),
  decimal: (value) => number(value, digits(0, 2)),
  usd: (value, largest) => `$${number(value, digits(largest < 1000 ? 2 : 0))}`,
  percent: (value, largest) => `${number(value * 100, digits(largest < 0.01 ? 2 : 1))}%`,
};
const isNumber = (value) => typeof value === 'number';
// The gateway sends exact decimals as text. They keep every digit, up to four decimals.
const DECIMAL = /^(-?)(\d+)(\.\d{1,4})\d*$/;
const isDecimal = (value) => typeof value === 'string' && DECIMAL.test(value);
const writeDecimal = (value) => value.replace(DECIMAL, (_, sign, whole, rest) => (sign && '−') + whole.replace(/\B(?=(\d{3})+$)/g, ',') + rest);

export function column(values, format) {
  const numbers = values.filter(isNumber).map(Math.abs);
  const largest = numbers.reduce((most, value) => Math.max(most, value), 0);
  const write = (value) => {
    if (value == null) return DASH;
    if (isNumber(value) && FORMATS[format]) return (value < 0 ? '−' : '') + FORMATS[format](value, largest);
    if (format === 'plain' && isDecimal(value)) return writeDecimal(value);
    if (format === 'date' && ISO_DATE.test(value)) return day.format(asDate(value));
    if (format === 'month' && ISO_DATE.test(value)) return month.format(asDate(value));
    return typeof value === 'object' ? JSON.stringify(value) : String(value);
  };
  return { write, right: numbers.length > 0 || (format === 'plain' && values.some(isDecimal)) };
}

// headers: { label, format, values }, one for each column.
export function table(headers) {
  const columns = headers.map(({ label, format, values }) => ({
    label, values, ...column(values, format ?? 'plain'),
  }));
  const rows = (columns[0]?.values ?? []).map((_, row) => el('tr', {}, columns.map(({ values, write, right }) =>
    el('td', { class: right && 'num' }, write(values[row])))));
  return el('div', { class: 'table-scroll', tabindex: '0' }, el('table', { class: 'data-table' },
    el('thead', {}, el('tr', {}, columns.map(({ label, right }) => el('th', { class: right && 'num', scope: 'col' }, label)))),
    el('tbody', {}, rows)));
}

// A query result as it came: every column under its own name, or under the title given for it.
export const resultTable = ({ columns, rows }, titles = {}) => table(columns.map((name, position) => ({
  label: titles[name] ?? name.replace(/_+/g, ' ').trim(), values: rows.map((row) => row[position]),
})));
