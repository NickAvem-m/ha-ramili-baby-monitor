// SPDX-License-Identifier: MIT
// Local, 24-unit outlines shared by the overview and the settings editor.
const circle = "M21.5 12a9.5 9.5 0 1 1-19 0 9.5 9.5 0 1 1 19 0Z";
const ring = "M9.5 20a3 3 0 0 0 5 0";
const muted = "M2.5 2.5l19 19M6.3 6.3C5 8.3 5.5 10.7 5 13l-1.6 3Q3 17.5 5 17.5h12.5M9.2 4Q12 2.6 15 4c4.1 2 3 6.4 4 9M12 3V1.9"+ring;
const phone = "M7.8 2h8.4Q18 2 18 4v16q0 2-1.8 2H7.8Q6 22 6 20V4q0-2 1.8-2ZM11 18.7h2";
const sliders = "M3 7h9m5 0h4M3 17h4m5 0h9M17 7a2.5 2.5 0 1 0-5 0 2.5 2.5 0 1 0 5 0ZM12 17a2.5 2.5 0 1 0-5 0 2.5 2.5 0 1 0 5 0Z";
const battery = "M4 6h13q2 0 2 2v8q0 2-2 2H4q-2 0-2-2V8q0-2 2-2ZM22 10.5v3";
const pencil = "M3 21l1.4-5.6 12.3-12.3q1.1-1.1 2.2 0l2 2q1.1 1.1 0 2.2L8.6 19.6ZM14 6l4 4";
const bell = "M12 2v1.5M5.4 10a6.6 6.6 0 0 1 13.2 0c0 2.7.6 3.9 1.8 5.8q.9 1.7-1.4 1.7H5q-2.3 0-1.4-1.7c1.2-1.9 1.8-3.1 1.8-5.8Z"+ring;
const person = "M12.5 7.5a4 4 0 1 1-8 0 4 4 0 1 1 8 0ZM1.5 20.5c.4-8 13.6-8 14 0";
const speaker = "M2 9h4l5.5-5v16L6 15H2Z";
const waves = "M15 8.3a5.5 5.5 0 0 1 0 7.4M18.1 5a10.2 10.2 0 0 1 0 14";
const paths = {
  "phone-ring-outline":"M3 4c-1 8 9 18 17 17q1.5-.2 1.5-1.6v-3.1q0-1-1.1-1.3l-4-1.1-2.6 2.2a18 18 0 0 1-6-6L10 7.5l-1-4q-.3-1-1.4-1h-3Q3.2 2.5 3 4ZM14 6a5 5 0 0 1 4 4M14 2a9 9 0 0 1 8 8",
  "baby-face-outline":"M4 10a8.2 8.2 0 0 1 16 0c3.5.5 3.5 5 0 5.5a8.6 8.6 0 0 1-16 0C.5 15 .5 10.5 4 10ZM13 3.6c-4.8.1-3.1 5.7.1 3.3M8.7 12v.7m6.6-.7v.7M10 16q2 1.9 4 0",
  "motion-sensor":"M12 4.3a1.8 1.8 0 1 1-3.6 0 1.8 1.8 0 1 1 3.6 0ZM2.5 12l2-3.5 4.5-.8 3.5 4H16M9 8l-1.3 6.2 4.4 2L13 22M7.8 14l-2 4.8L2 21M15.7 5.2q2.2.6 2.6 3M16 1.9q4.9 1 5.8 6",
  waveform:"M2 10v4m4-8v12m4-16v20m4-14v8m4-11v14m4-9v4",
  "battery-low":battery+"M5.5 9.5v5",
  "battery-alert-variant-outline":battery+"M10.5 9v3m0 2.8v.1",
  "access-point-network":"M2 9a14.7 14.7 0 0 1 20 0M5 12.5a10 10 0 0 1 14 0M8 16a5.7 5.7 0 0 1 8 0M12 19.3v.3",
  thermometer:"M9 12.7V5a3 3 0 0 1 6 0v7.7a5.1 5.1 0 1 1-6 0ZM12 9v8m1.2 0a1.2 1.2 0 1 1-2.4 0 1.2 1.2 0 1 1 2.4 0ZM18 5h2m-2 4h1",
  "chevron-right":"M9.5 5.5 16 12l-6.5 6.5",
  "chevron-left":"M14.5 5.5 8 12l6.5 6.5",
  "chevron-down":"M5.5 9.5 12 16l6.5-6.5",
  "arrow-left":"M10.5 4.5 3 12l7.5 7.5M3 12h18",
  "arrow-right":"M13.5 4.5 21 12l-7.5 7.5M3 12h18",
  close:"M5.5 5.5l13 13m0-13-13 13",
  check:"M4 12.5 9.5 18 20 6.5",
  "bell-off-outline":muted,
  "bell-off":muted,
  "bell-outline":bell,
  "bell-check-outline":bell+"M9 11l2 2 4-4",
  "bell-ring-outline":bell+"M1.7 9q.3-4 3-6m14.6 0q2.7 2 3 6",
  "volume-high":speaker+waves,
  "volume-off":speaker+"M16 9l6 6m-6 0 6-6",
  pause:"M8 5v14m8-14v14",
  play:"M6.5 4.1v15.8L20 12Z",
  "pause-circle-outline":circle+"M9.5 8v8m5-8v8",
  "weather-night":"M21.5 14.3A9.6 9.6 0 0 1 9.7 2.5a9.8 9.8 0 1 0 11.8 11.8ZM17.5 3.3V8m-2.3-2.4h4.6",
  "timer-sand":"M5 2.5h14m-14 19h14M6 3v3c0 3 4 4.1 4 6s-4 3-4 6v3m12-18v3c0 3-4 4.1-4 6s4 3 4 6v3M7.4 8h9.2",
  cellphone:phone,
  "cellphone-plus":phone+"M12 7v6m-3-3h6",
  "eye-outline":"M1.5 12Q12-3 22.5 12 12 27 1.5 12ZM15.4 12a3.4 3.4 0 1 1-6.8 0 3.4 3.4 0 1 1 6.8 0Z",
  "account-outline":"M16.2 7.5a4.2 4.2 0 1 1-8.4 0 4.2 4.2 0 1 1 8.4 0ZM4 21c.4-8.7 15.6-8.7 16 0",
  "account-group-outline":person+"M16 4a3.7 3.7 0 0 1 0 7.2m1.5 3.5q4.5 1 4.8 5.8",
  "account-check-outline":person+"M15 11l2.4 2.4L22 8.8",
  "account-voice":person+waves,
  "account-cog-outline":person+"M21.3 11a3.1 3.1 0 1 1-6.2 0 3.1 3.1 0 1 1 6.2 0ZM18.2 6.3v1.5m0 6.4v1.5M14.2 8.6l1.3.8m5.4 3.2 1.3.8M14.2 13.4l1.3-.8m5.4-3.2 1.3-.8",
  "home-outline":"M2 11 12 2.5 22 11M4 9.5v10q0 2 2 2h3v-7h6v7h3q2 0 2-2v-10",
  "information-outline":circle+"M12 7.2v.2M11 11h1v5.5h1",
  "check-circle-outline":circle+"M7.6 12.3l3.1 3.1 5.9-6.6",
  "alert-circle-outline":circle+"M12 7.2v6m0 3.2v.2",
  "microphone-outline":"M8.5 5.5a3.5 3.5 0 0 1 7 0v5a3.5 3.5 0 0 1-7 0ZM5 10.5a7 7 0 0 0 14 0M12 17.5V22m-3 0h6",
  history:"M2.5 4v5h5M3 9a9.3 9.3 0 1 1 .4 7M12 7v5l3.5 2",
  "tune-variant":sliders,
  tune:sliders,
  "text-box-search-outline":"M11 21H6q-2 0-2-2V5q0-2 2-2h12q2 0 2 2v5M8 7h8m-8 4h3M20 16a4 4 0 1 1-8 0 4 4 0 1 1 8 0ZM19 19l3 3",
  cctv:"M2 8 17 2l3 7-15 6ZM19 6l2.5-.5 1 2.5-2.5 1M9 13.5l2 5.5H4m0-3v6",
  "pencil-outline":pencil,
  pencil,
  plus:"M4 12h16M12 4v16",
  "minus-circle-outline":circle+"M7.8 12h8.4",
  "link-variant":"M8.8 15.2l6.4-6.4M8.3 9l-4.7 4.7a4.8 4.8 0 0 0 6.7 6.7l4.7-4.7M9 8.3l4.7-4.7a4.8 4.8 0 0 1 6.7 6.7L15.7 15",
  "send-outline":"M2 10 22 2 14 22l-3.1-8.9ZM11 13 22 2",
  "access-point-network-off":"M2.5 2.5l19 19M2 9q1.7-1.7 4-2.6m4.4-1.2Q16.7 4.6 22 9M5 12.5q2.4-2.3 5-2.6m5 .2q2.4.9 4 2.4M8 16q2-2.4 5.9-1.4M12 19.3v.3",
  "clipboard-check-outline":"M8 4H6Q4 4 4 6v14q0 2 2 2h12q2 0 2-2V6q0-2-2-2h-2M9 2h6q1 0 1 1v2q0 1-1 1H9Q8 6 8 5V3q0-1 1-1ZM8 14l2.7 2.7 5.6-6.1",
  connection:"M6.5 5h11v6h-11ZM12 11v5M2 16h20M5 16v4m14-4v4m-7-4v4",
  "timer-outline":"M20.2 13.6a8.2 8.2 0 1 1-16.4 0 8.2 8.2 0 1 1 16.4 0ZM9.5 2h5M12 2v3M18 7.6l2-2M12 14l3-4",
  alarm:"M20.4 13a8.4 8.4 0 1 1-16.8 0 8.4 8.4 0 1 1 16.8 0ZM12 8v5l3 1.8M2 6l4-4m12 0 4 4M6.5 19.5 4.5 22m13-2.5 2 2.5",
  "image-outline":"M5 3.5h14q2.5 0 2.5 2.5v12q0 2.5-2.5 2.5H5q-2.5 0-2.5-2.5V6q0-2.5 2.5-2.5ZM3 17l4-4 3 3 6-6 5 5M10 8.5a1.5 1.5 0 1 1-3 0 1.5 1.5 0 1 1 3 0Z",
  android:"M4 11a8 8 0 0 1 16 0ZM7 4.5l-1.7-2m11.7 2 1.7-2M9 7.7v.2m6-.2v.2M5 11v6q0 2 2 2h10q2 0 2-2v-6M2 12v4m20-4v4m-13 3v3m6-3v3",
  apple:"M12.5 5Q13 2.7 16 1.8M20 8q-1.8-2.5-5-1.7l-3 1-3-1c-4.4-1-7 3.3-5.5 9.1C4.5 19 7 23 9.3 21.9c2-.9 3.4-.9 5.4 0s4.2-1.4 5.8-5.5C16 14.5 16 10.1 20 8Z",
  "view-grid-outline":"M4 3h5q1 0 1 1v5q0 1-1 1H4q-1 0-1-1V4q0-1 1-1ZM15 3h5q1 0 1 1v5q0 1-1 1h-5q-1 0-1-1V4q0-1 1-1ZM4 14h5q1 0 1 1v5q0 1-1 1H4q-1 0-1-1v-5q0-1 1-1ZM15 14h5q1 0 1 1v5q0 1-1 1h-5q-1 0-1-1v-5q0-1 1-1Z",
  "cog-outline":"M10 2h4l.6 2.6 2.5 1.5 2.6-.8 2 3.4-2 2v2.6l2 2-2 3.4-2.6-.8-2.5 1.5L14 22h-4l-.6-2.6-2.5-1.5-2.6.8-2-3.4 2-2v-2.6l-2-2 2-3.4 2.6.8 2.5-1.5ZM15.5 12a3.5 3.5 0 1 1-7 0 3.5 3.5 0 1 1 7 0Z"
};

const iconPath=name=>typeof name==="string"&&Object.hasOwn(paths,name)?paths[name]:paths["information-outline"];
const iconClass=cls=>("ic "+String(cls).replace(/[^a-zA-Z0-9 _-]/g,"")).trim();
const iconStyle=size=>"--s:"+(Number.isFinite(size)?size:21)+"px;stroke-width:1.65";

export function ic(name,size=21,cls=""){
  return `<svg aria-hidden="true" class="${iconClass(cls)}" viewBox="0 0 24 24" style="${iconStyle(size)}"><path d="${iconPath(name)}"/></svg>`;
}

export function iconNode(name,cls=""){
  const ns="http://www.w3.org/2000/svg";
  const svg=document.createElementNS(ns,"svg");
  svg.setAttribute("aria-hidden","true");
  svg.setAttribute("class",iconClass(cls));
  svg.setAttribute("viewBox","0 0 24 24");
  svg.setAttribute("style",iconStyle(21));
  svg.setAttribute("width","21");
  svg.setAttribute("height","21");
  svg.setAttribute("fill","none");
  svg.setAttribute("stroke","currentColor");
  svg.setAttribute("stroke-linecap","round");
  svg.setAttribute("stroke-linejoin","round");
  const path=document.createElementNS(ns,"path");
  path.setAttribute("d",iconPath(name));
  svg.append(path);
  return svg;
}
