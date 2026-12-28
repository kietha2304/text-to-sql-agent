// Draws the agent's charts. The agent sends a Vega-Lite specification that says what to plot. This
// adds the rows, the page's look, the size, and a hover line on lines over time.

import { el, token } from './page.js';

const AXIS_ROOM = 70; // width a small panel needs for its own labels
const HEIGHT = 260;
const PANEL_HEIGHT = 150;
const GAP = 20; // between panels
const BAR_STEP = 30;

export const canDraw = () => typeof globalThis.vegaEmbed === 'function';

// A chart must never fetch anything.
const refuse = () => Promise.reject(new Error('Charts cannot load anything.'));
const noLoader = { load: refuse, sanitize: refuse, http: refuse, file: refuse };

// Returns the box, and draws in it once it has a width, then again when the width changes. onError
// gets called when the chart cannot be drawn.
export function chartBox(block, onError) {
  const box = el('div', { class: 'chart-box', role: 'group', 'aria-label': block.title });
  let view = null;
  let width = 0;
  let latest = 0;
  const draw = async () => {
    const mine = ++latest;
    try {
      const drawing = el('div');
      const made = await vegaEmbed(drawing, complete(block, width), {
        mode: 'vega-lite', renderer: 'svg', actions: false, ast: true, loader: noLoader, logLevel: 1,
        tooltip: { formatTooltip },
      });
      if (mine !== latest) { made.finalize(); return; }
      view?.finalize();
      view = made;
      box.replaceChildren(drawing);
    } catch (error) {
      if (mine === latest) onError(error);
    }
  };
  const observer = new ResizeObserver(([entry]) => {
    const now = Math.floor(entry.contentRect.width);
    if (now === 0 || now === width) return;
    width = now;
    draw();
  });
  observer.observe(box);
  // The colours come from the page's tokens, so a change between light and dark needs a new drawing.
  const scheme = matchMedia('(prefers-color-scheme: dark)');
  scheme.addEventListener('change', draw);
  const discard = () => {
    latest += 1;
    observer.disconnect();
    scheme.removeEventListener('change', draw);
    view?.finalize();
  };
  return { box, discard };
}

function complete(block, width) {
  const rows = block.rows.map((row) => Object.fromEntries(block.columns.map((name, index) => [name, row[index]])));
  const spec = withDates(sized(withHoverLine(block.spec, rows), width, rows), rows);
  return {
    ...spec,
    data: { values: rows },
    ...(isSingle(spec) && { autosize: { type: 'fit-x', contains: 'padding' } }),
    config: look(),
  };
}

// ----------------------------------------------------------------- dates

// Vega-Lite would read 2026-12-01 as midnight UTC, which is still November in half the world. So
// each part of the chart gets a last step that reads its dates as days here. It comes last because
// the agent's own filters compare dates as they are written, such as datum.month >= '2026-01-01'.
function withDates(spec, rows, inherited = {}) {
  const encoding = { ...inherited, ...spec.encoding };
  const inside = (part) => withDates(part, rows, encoding);
  const changed = { ...spec };
  for (const key of ['layer', 'hconcat', 'vconcat', 'concat']) {
    if (spec[key]) changed[key] = spec[key].map(inside);
  }
  if (spec.spec) changed.spec = inside(spec.spec);
  if (!spec.mark) return changed;

  const steps = Object.values(encoding).flat()
    .filter((channel) => typeof channel?.field === 'string' && (channel.type === 'temporal' || channel.timeUnit))
    .map(({ field }) => [field, dateFormat(rows.find((row) => row[field] != null)?.[field])])
    .filter(([, format]) => format)
    .map(([field, format]) => {
      const value = `datum[${JSON.stringify(field)}]`;
      return [field, { calculate: `isString(${value}) ? timeParse(${value}, '${format}') : ${value}`, as: field }];
    });
  if (steps.length) changed.transform = [...(spec.transform ?? []), ...new Map(steps).values()];
  return changed;
}

function dateFormat(example) {
  if (/^\d{4}-\d{2}-\d{2}$/.test(example)) return '%Y-%m-%d';
  return /^\d{4}-\d{2}$/.test(example) ? '%Y-%m' : null;
}

// ------------------------------------------------------------------ size

const COMPOSED = ['hconcat', 'vconcat', 'concat', 'repeat', 'facet'];
const isSingle = (spec) => !COMPOSED.some((key) => key in spec)
  && !['row', 'column', 'facet'].some((channel) => spec.encoding?.[channel]);
const isCategory = (channel) => channel?.field && ['nominal', 'ordinal'].includes(channel.type);
const valuesOf = (rows, field) => [...new Set(rows.map((row) => row[field]))];
const longest = (values) => Math.max(0, ...values.map((value) => String(value).length));

// Gives every panel its share of the width. A height the agent chose is kept.
function sized(spec, width, rows) {
  for (const kind of ['hconcat', 'vconcat', 'concat']) {
    if (!spec[kind]) continue;
    const count = spec[kind].length;
    const across = { hconcat: count, vconcat: 1, concat: Math.min(spec.columns ?? count, count) }[kind];
    return { ...spec, [kind]: spec[kind].map((part) => sizedPanel(part, Math.floor(width / across) - GAP, rows, 200)) };
  }
  if (spec.repeat) {
    const wraps = Array.isArray(spec.repeat);
    const count = wraps ? spec.repeat.length : spec.repeat.column?.length ?? 1;
    const across = wraps ? Math.min(spec.columns ?? 2, count) : count;
    return { ...spec, ...(wraps && { columns: across }), spec: sizedPanel(spec.spec, Math.floor(width / across) - GAP, rows, PANEL_HEIGHT) };
  }
  if (spec.facet) {
    const { facet, across } = facets(spec.facet, spec.columns, width, rows);
    return { ...spec, facet, ...(facet.field && { columns: across }), spec: unit(spec.spec, shared(width, across), rows, PANEL_HEIGHT) };
  }
  const { encoding = {} } = spec;
  if (encoding.facet) {
    const { facet, across } = facets(encoding.facet, encoding.facet.columns, width, rows);
    return unit({ ...spec, encoding: { ...encoding, facet: { ...facet, columns: across } } }, shared(width, across), rows, PANEL_HEIGHT);
  }
  if (encoding.row || encoding.column) {
    const { facet, across } = facets({ row: encoding.row, column: encoding.column }, null, width, rows);
    return unit({ ...spec, encoding: { ...encoding, ...facet } }, shared(width, across), rows, encoding.row ? PANEL_HEIGHT : HEIGHT);
  }
  return unit(spec, width, rows, HEIGHT);
}

// Panels made from one field share their axis. The name above each panel is enough of a heading.
const shared = (width, across) => Math.max(100, Math.floor((width - AXIS_ROOM) / across) - GAP);
const untitled = (facet) => facet && { ...facet, header: { ...facet.header, title: null } };

function facets(facet, columns, width, rows) {
  if (facet.field) {
    const fits = Math.max(1, Math.floor(width / 200));
    return { facet: untitled(facet), across: Math.min(columns ?? 3, fits, valuesOf(rows, facet.field).length) };
  }
  const { row, column } = facet;
  return {
    facet: { ...(row && { row: untitled(row) }), ...(column && { column: untitled(column) }) },
    across: column?.field ? valuesOf(rows, column.field).length : 1,
  };
}

// A panel with its own axis, which Vega-Lite adds outside the width.
function sizedPanel(spec, width, rows, height) {
  if (!isSingle(spec)) return sized(spec, width, rows);
  const { y } = spec.encoding ?? {};
  const labels = isCategory(y) ? Math.min(180, longest(valuesOf(rows, y.field)) * 7) + 40 : AXIS_ROOM;
  return unit(spec, Math.max(100, width - labels), rows, height);
}

function unit(spec, width, rows, height) {
  const y = spec.encoding?.y ?? spec.layer?.map((layer) => layer.encoding?.y).find(Boolean);
  const drawn = { ...spec, width, height: spec.height ?? (isCategory(y) ? { step: BAR_STEP } : height) };
  return tidy(drawn, width, rows);
}

// -------------------------------------------------------- labels and keys

function tidy(spec, width, rows) {
  const type = spec.mark?.type ?? spec.mark;
  const encoding = { ...spec.encoding };
  for (const channel of ['color', 'fill', 'stroke']) {
    const { field, type: kind, legend } = encoding[channel] ?? {};
    // A scale from little to much keeps its title: without it, nothing says what it measures.
    if (kind !== 'nominal' || !field || legend === null) continue;
    const room = longest(valuesOf(rows, field)) * 7.5 + 40;
    encoding[channel] = {
      ...encoding[channel],
      legend: { columns: Math.max(1, Math.floor(width / room)), ...(type === 'line' && { symbolType: 'stroke', symbolStrokeWidth: 3 }), ...legend, title: null },
    };
  }
  if (encoding.size?.field && encoding.size.legend !== null) {
    const legend = { orient: 'bottom', symbolType: 'circle', symbolFillColor: token('--text-muted'), ...encoding.size.legend };
    encoding.size = { ...encoding.size, legend };
  }
  for (const channel of ['x', 'y']) {
    const { field, type: kind, timeUnit } = encoding[channel] ?? {};
    // On a time axis a month's label sits where the month begins, beside its bar. As steps it sits
    // under it. Only when no month is missing, because steps would hide the gap.
    if (['bar', 'rect'].includes(type) && kind === 'temporal' && timeUnit === 'yearmonth' && allMonths(valuesOf(rows, field))) {
      const { axis } = encoding[channel];
      encoding.tooltip ??= tooltips(encoding);
      encoding[channel] = { ...encoding[channel], type: 'ordinal', axis: axis === null ? null : { format: '%b %Y', ...axis } };
    }
  }
  return {
    ...spec,
    ...(spec.encoding && { encoding }),
    ...(spec.layer && { layer: spec.layer.map((layer) => tidy(layer, width, rows)) }),
  };
}

// The same values Vega-Lite shows by default, which would not write a month on a step as a month.
const tooltips = (encoding) => ['x', 'y', 'color'].map((channel) => encoding[channel]).filter((each) => each?.field)
  .map(({ field, type, title, timeUnit, aggregate, axis, legend }) => ({
    field, type, title: title ?? field, ...(aggregate && { aggregate }),
    ...(timeUnit ? { timeUnit, format: '%B %Y' } : { format: (axis ?? legend)?.format }),
  }));

function allMonths(dates) {
  const months = dates.filter(Boolean).map((date) => Number(date.slice(0, 4)) * 12 + Number(date.slice(5, 7)));
  const different = new Set(months).size;
  return different > 0 && Math.max(...months) - Math.min(...months) + 1 === different;
}

// ----------------------------------------------------------------- hover

const NEVER_SHOWN = new Set(['null', 'undefined', 'NaN']);

// The value under the pointer, as text only.
function formatTooltip(value) {
  const list = el('dl');
  const entries = typeof value === 'object' ? Object.entries(value) : [['', String(value)]];
  for (const [name, shown] of entries) {
    if (shown == null || NEVER_SHOWN.has(String(shown))) continue;
    list.append(el('dt', {}, name), el('dd', {}, String(shown)));
  }
  return list.outerHTML;
}

// A line two pixels wide is hard to point at. This shows every series at the date nearest to the
// pointer. Only for a plain line or area with one row for each date and series.
function withHoverLine(spec, rows) {
  const { mark, encoding = {}, ...rest } = spec;
  const { x, y, color, ...others } = encoding;
  const isPlain = ['line', 'area'].includes(mark?.type ?? mark) && x?.field && x.type === 'temporal'
    && y?.field && y.type === 'quantitative' && (!color || color.field) && !Object.keys(others).some((channel) => channel !== 'tooltip')
    && !rest.transform && !rest.params;
  if (!isPlain) return spec;

  const names = color ? [...new Set(rows.map((row) => row[color.field]))] : [null];
  const byDate = new Map();
  for (const row of rows) {
    const date = row[x.field];
    if (!byDate.has(date)) byDate.set(date, { [x.field]: date });
    const at = byDate.get(date);
    const series = `series${names.indexOf(color ? row[color.field] : null)}`;
    if (series in at) return spec; // the chart adds rows up, so they are not what it shows
    at[series] = row[y.field];
  }
  const when = { field: x.field, type: 'temporal', ...(x.timeUnit && { timeUnit: x.timeUnit }) };
  const monthly = [...byDate.keys()].every((date) => /-01$/.test(date));
  const hover = {
    data: { values: [...byDate.values()] },
    mark: { type: 'rule', color: token('--axis'), strokeWidth: 1 },
    params: [{ name: 'hover', select: { type: 'point', encodings: ['x'], nearest: true, on: 'pointermove', clear: 'pointerleave' } }],
    encoding: {
      x: when,
      opacity: { condition: { param: 'hover', empty: false, value: 1 }, value: 0 },
      tooltip: [
        { ...when, title: x.title ?? 'Date', format: x.axis?.format ?? (monthly ? '%B %Y' : '%a %-d %b %Y') },
        ...names.map((name, index) => ({
          field: `series${index}`, type: 'quantitative', format: y.axis?.format ?? ',.2~f',
          title: name === null ? y.title ?? y.field : String(name),
        })),
      ],
    },
  };
  return { ...rest, layer: [hover, { mark, encoding: { x, y, ...(color && { color }) } }] };
}

// ------------------------------------------------------------------ look

function look() {
  const muted = token('--text-muted');
  const surface = token('--surface');
  const series = [1, 2, 3, 4, 5, 6].map((number) => token(`--series-${number}`));
  const ramp = { scheme: [token('--ramp-low'), token('--ramp-middle'), token('--ramp-high')] };
  const small = { labelFontSize: 12, titleFontSize: 12, labelColor: muted, titleColor: muted, titleFontWeight: 500 };
  return {
    background: 'transparent',
    font: getComputedStyle(document.body).fontFamily,
    view: { stroke: null },
    mark: { color: series[0], tooltip: true },
    line: { strokeWidth: 2, strokeJoin: 'round', strokeCap: 'round' },
    bar: { cornerRadiusEnd: 4, stroke: surface, strokeWidth: 1, continuousBandSize: 14 },
    arc: { stroke: surface, strokeWidth: 2 },
    rect: { stroke: surface, strokeWidth: 2 },
    point: { filled: true, size: 70, opacity: 0.9 },
    circle: { size: 70, opacity: 0.9 },
    rule: { color: muted },
    text: { color: token('--text-secondary'), fontSize: 12 },
    axis: { ...small, domainColor: token('--axis'), gridColor: token('--grid'), grid: false, ticks: false, labelPadding: 8, titlePadding: 10, labelLimit: 180 },
    axisQuantitative: { grid: true, domain: false, tickCount: 5 },
    axisTemporal: { labelFlush: false, labelOverlap: true, labelSeparation: 12 },
    axisXDiscrete: { labelAngle: 0, labelOverlap: true },
    legend: {
      ...small, labelColor: token('--text-secondary'), labelFontSize: 13, orient: 'top', symbolType: 'square', symbolSize: 100,
      symbolStrokeWidth: 0, columnPadding: 14, labelLimit: 200, offset: 10,
    },
    header: { ...small, labelFontSize: 13, labelColor: token('--text-secondary') },
    scale: { barBandPaddingInner: 0.3, rectBandPaddingInner: 0 },
    range: {
      category: series, ordinal: ramp, ramp, heatmap: ramp,
      diverging: { scheme: [token('--negative'), token('--middle'), series[0]] },
    },
  };
}
