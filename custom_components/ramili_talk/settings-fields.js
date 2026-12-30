// SPDX-License-Identifier: MIT
// The same serialized fields are used by the options and camera pairing flows.
// Never post arbitrary object keys, hidden camera choices or a guessed field type.
function fieldType(field) {
  const keys = Object.keys(field.selector || {});
  const kind = field.type ?? keys[0];
  if (typeof field.name !== "string" || !field.name || field.name in Object.prototype ||
      keys.length > 1 || (field.type && keys.length) ||
      !["boolean", "expandable", "object", "text", "time", "number", "select", "entity"].includes(kind)) {
    throw new TypeError("Unsupported Ramili field");
  }
  return kind;
}

function children(field) {
  if (field.type === "expandable") return field.schema;
  const object = field.selector?.object;
  if (!object) return null;
  if (object.multiple || !object.fields) throw new TypeError("Unsupported object selector");
  return Object.entries(object.fields).map(([name, config]) => ({...config, name}));
}

function visible(field, data) {
  const rule = field.visible;
  if (!rule) return true;
  const current = data[rule.field];
  switch (rule.operator) {
    case "eq": return current === rule.value;
    case "not_in": return !rule.value.includes(current);
    default: throw new TypeError("Unsupported visibility rule");
  }
}

export function defaults(schema, suggested = {}) {
  const data = {};
  for (const field of schema) {
    const {name} = field;
    const type = fieldType(field);
    const group = children(field);
    const value = suggested[name] ?? field.description?.suggested_value ?? field.default;
    if (group) data[name] = defaults(group, value);
    else if (field.selector?.select?.multiple) data[name] = [...(value ?? [])];
    else if (value != null) data[name] = value;
    else if (type === "boolean") data[name] = false;
  }
  return data;
}

export function submission(schema, data) {
  const result = {};
  for (const field of schema) {
    const {name} = field;
    const type = fieldType(field);
    if (!visible(field, data)) continue;
    const value = data[name];
    const group = children(field);
    if (group) {
      // Expanded/collapsed is presentation only. Both states carry the stored settings.
      result[name] = submission(group, value ?? {});
    } else if (field.selector?.select?.multiple) {
      if (value != null && (!Array.isArray(value) || value.some(v => typeof v !== "string"))) {
        throw new TypeError("Invalid selection");
      }
      result[name] = [...(value ?? [])];
    } else if (value != null && value !== "") {
      if ((type === "number" && !Number.isFinite(value)) ||
          (type === "boolean" && typeof value !== "boolean") ||
          (type !== "boolean" && type !== "number" && typeof value !== "string")) {
        throw new TypeError("Invalid field value");
      }
      result[name] = value;
    }
  }
  return result;
}

function el(tag, className = "", text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text != null) node.textContent = text;
  return node;
}

const matches = (rule, value) =>
  rule == null || (Array.isArray(rule) ? rule.includes(value) : rule === value);

function entities(hass, config) {
  const filters = Array.isArray(config.filter) ? config.filter : [config.filter ?? config];
  const options = [];
  for (const [id, state] of Object.entries(hass.states)) {
    const entry = hass.entities?.[id];
    if (!filters.some(f => matches(f.domain, id.split(".")[0]) &&
        matches(f.integration, entry?.platform) &&
        matches(f.device_class, state.attributes.device_class))) continue;
    const title = state.attributes.friendly_name;
    options.push({value: id, label: title ? title + " · " + id : id});
  }
  return options.sort((a, b) => a.label.localeCompare(b.label));
}

function choices(config, context) {
  const labels = context.selectors?.[config.translation_key]?.options;
  return config.options.map(option => typeof option === "string"
    ? {value: option, label: labels?.[option] ?? option} : option);
}

function checklist(parent, field, title, data, context, change) {
  const {name} = field;
  const list = el("div", "recip");
  list.setAttribute("role", "group");
  list.setAttribute("aria-label", title);
  parent.append(el("span", "legend", title), list);
  for (const option of choices(field.selector.select, context)) {
    const item = el("label", "check");
    const box = el("input");
    box.type = "checkbox";
    box.dataset.key = name;
    box.value = option.value;
    box.checked = data[name].includes(box.value);
    box.addEventListener("change", () => {
      const selected = new Set(data[name]);
      if (box.checked) selected.add(box.value);
      else selected.delete(box.value);
      change([...selected]);
    });
    item.append(box, el("span", "", option.label));
    list.append(item);
  }
}

let nextList = 0;

function control(parent, field, title, value, context, change) {
  const type = fieldType(field);
  const config = field.selector?.[type] ?? {};
  const name = field.name;
  if (type === "boolean") {
    const row = el("label", "spread");
    const label = el("span", "switch");
    const box = el("input");
    box.type = "checkbox";
    box.setAttribute("role", "switch");
    box.setAttribute("aria-label", title);
    box.dataset.key = name;
    box.checked = value === true;
    box.addEventListener("change", () => change(box.checked));
    label.append(box);
    row.append(el("span", "title", title), label);
    parent.append(row);
    return;
  }
  const label = el("label", "field");
  const rawUnit = config.unit_of_measurement;
  const unit = context.ru ? ({min:"мин",s:"с"}[rawUnit] || rawUnit) : rawUnit;
  label.append(el("span", "", unit ? title + " · " + unit : title));
  let editor;
  if (type === "select" || type === "entity") {
    const options = type === "entity" ? entities(context.hass, config) : choices(config, context);
    if (config.custom_value) {
      editor = el("input");
      editor.type = "text";
      const hints = el("datalist");
      hints.id = "ramili-suggestions-" + (++nextList);
      for (const option of options) hints.append(new Option(option.label, option.value));
      editor.setAttribute("list", hints.id);
      label.append(hints);
    } else {
      editor = el("select");
      const placeholder = field.required ? (context.ru ? "Выберите…" : "Select…") : "—";
      editor.append(new Option(placeholder, ""));
      for (const option of options) editor.append(new Option(option.label, option.value));
      // Do not silently switch to a different device when HA loses the original one.
      if (value && !options.some(o => o.value === value)) {
        editor.append(new Option(value + (context.ru ? " · Недоступно" : " · Unavailable"), value));
      }
    }
  } else {
    editor = el("input");
    editor.type = type;
    if (type === "time" && value?.length > 5 && !value.endsWith(":00")) editor.step = "1";
    if (type === "number") {
      for (const key of ["min", "max", "step"]) {
        if (config[key] != null) editor[key] = config[key];
      }
    }
  }
  editor.dataset.key = name;
  editor.value = value ?? "";
  editor.required = Boolean(field.required);
  editor.addEventListener(editor.tagName === "SELECT" ? "change" : "input", () => {
    change(type === "number" && editor.value !== "" ? editor.valueAsNumber : editor.value);
  });
  label.append(editor);
  parent.append(label);
}

// Use labels only as text. Device names, user input and option labels may contain markup.
export function renderFields(parent, schema, data, context) {
  const {labels, errors} = context;
  const conditional = [];
  function refresh() {
    for (const [field, wrapper] of conditional) {
      wrapper.hidden = !visible(field, data);
      for (const input of wrapper.querySelectorAll("input,select")) input.disabled = wrapper.hidden;
    }
  }
  for (const field of schema) {
    const type = fieldType(field);
    const name = field.name;
    const group = children(field);
    const section = labels?.sections?.[name];
    const title = field.label ?? section?.name ?? labels?.data?.[name] ?? name;
    const wrapper = el("div", "form-item");
    const description = labels?.data_description?.[name];
    const change = value => {
      data[name] = value;
      refresh();
      context.change();
    };
    if (group) {
      const content = el("div", "fields");
      const nested = el("details");
      nested.open = type === "object" || field.expanded || group.some(f => errors?.[f.name]);
      nested.append(el("summary", "", title), content);
      wrapper.append(nested);
      renderFields(content, group, data[name], {...context, labels: section});
    } else if (field.selector?.select?.multiple) {
      checklist(wrapper, field, title, data, context, change);
    } else {
      control(wrapper, field, title, data[name], context, change);
    }
    // HA's object hint refers to its pencil dialog. Here the fields are already visible.
    if (description && type !== "object") wrapper.append(el("span", "sub", description));
    if (errors?.[name]) wrapper.append(el("div", "err", errors[name]));
    if (field.visible) conditional.push([field, wrapper]);
    parent.append(wrapper);
  }
  refresh();
}
