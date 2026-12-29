// SPDX-License-Identifier: MIT
// Settings are built from native HA cards and the owner's selected registry entries.
(() => {
  const TAG = "ramili-panel";
  if (customElements.get(TAG)) return;
  const layout = {
  "heading": {
    "type": "heading",
    "heading": "Камеры · Видеоняни",
    "heading_style": "title",
    "icon": "mdi:baby-face-outline",
    "grid_options": {
      "columns": "full",
      "rows": "auto"
    }
  },
  "selector": {
    "type": "tile",
    "grid_options": {
      "columns": "full",
      "rows": "auto"
    },
    "entity": "$alerts",
    "name": "Уведомления и вызов",
    "icon": "mdi:bell-outline",
    "color": "teal",
    "show_entity_picture": false,
    "hide_state": true,
    "vertical": false,
    "tap_action": {
      "action": "none"
    },
    "icon_tap_action": {
      "action": "none"
    },
    "features": [
      {
        "type": "select-options",
        "style": "dropdown"
      }
    ],
    "features_position": "inline"
  },
  "RV100": {
    "monitor": [
      {
        "type": "picture-elements",
        "camera_image": "$camera",
        "camera_view": "live",
        "aspect_ratio": "16:9",
        "elements": [
          {
            "type": "image",
            "entity": "$camera",
            "title": "$subtitle",
            "image": "data:image/svg+xml;charset=UTF-8,%3Csvg%20xmlns%3D%22http%3A%2F%2Fwww.w3.org%2F2000%2Fsvg%22%20width%3D%22384%22%20height%3D%22216%22%20viewBox%3D%220%200%20384%20216%22%3E%3Cdefs%3E%3ClinearGradient%20id%3D%22f%22%20x1%3D%220%22%20x2%3D%220%22%20y1%3D%220%22%20y2%3D%221%22%3E%3Cstop%20stop-color%3D%22%23081320%22%20stop-opacity%3D%220%22%2F%3E%3Cstop%20offset%3D%221%22%20stop-color%3D%22%2305121D%22%20stop-opacity%3D%22.85%22%2F%3E%3C%2FlinearGradient%3E%3C%2Fdefs%3E%3Crect%20y%3D%22158%22%20width%3D%22384%22%20height%3D%2258%22%20fill%3D%22url%28%23f%29%22%2F%3E%3Ctext%20x%3D%2214%22%20y%3D%22186%22%20font-size%3D%2217%22%20font-family%3D%22Roboto%2CArial%2Csans-serif%22%20font-weight%3D%22600%22%20fill%3D%22white%22%3ERV100%3C%2Ftext%3E%3Ctext%20x%3D%2214%22%20y%3D%22205%22%20font-size%3D%2213%22%20font-family%3D%22Roboto%2CArial%2Csans-serif%22%20font-weight%3D%22500%22%20fill%3D%22%23e1eaf2%22%3E%D0%94%D0%B5%D1%82%D1%81%D0%BA%D0%B0%D1%8F%3C%2Ftext%3E%3C%2Fsvg%3E",
            "aspect_ratio": "16:9",
            "tap_action": {
              "action": "more-info"
            },
            "hold_action": {
              "action": "more-info"
            },
            "style": {
              "width": "100%",
              "left": "50%",
              "top": "50%"
            }
          },
          {
            "type": "custom:ramili-ptz-overlay",
            "stop": "$ptz_stop",
            "privacy": "$privacy",
            "style": {
              "left": "0%",
              "top": "0%",
              "width": "100%",
              "height": "100%",
              "transform": "none",
              "pointer-events": "none"
            },
            "camera": "$camera"
          },
          {
            "type": "conditional",
            "conditions": [
              {
                "condition": "state",
                "entity": "$night_vision",
                "state_not": [
                  "unknown",
                  "unavailable"
                ]
              }
            ],
            "elements": [
              {
                "type": "state-label",
                "entity": "$night_vision",
                "title": "Ночное видение · нажать для смены, удерживать для выбора",
                "prefix": "ИК · ",
                "tap_action": {
                  "action": "perform-action",
                  "perform_action": "select.select_next",
                  "target": {
                    "entity_id": "$night_vision"
                  },
                  "data": {
                    "cycle": true
                  }
                },
                "style": {
                  "transform": "none",
                  "color": "#fff",
                  "font-size": "12px",
                  "font-weight": "500",
                  "text-shadow": "0 1px 3px #000",
                  "line-height": "12px",
                  "border-radius": "12px",
                  "font-variant-numeric": "tabular-nums",
                  "top": "7px",
                  "right": "8px",
                  "background": "rgba(4, 17, 26, 0.67)"
                },
                "hold_action": {
                  "action": "more-info"
                }
              }
            ]
          },
          {
            "type": "conditional",
            "conditions": [
              {
                "condition": "state",
                "entity": "$temperature",
                "state_not": [
                  "unknown",
                  "unavailable"
                ]
              }
            ],
            "elements": [
              {
                "type": "state-label",
                "entity": "$temperature",
                "title": "Температура воздуха",
                "tap_action": {
                  "action": "more-info"
                },
                "style": {
                  "transform": "none",
                  "color": "#fff",
                  "font-size": "13px",
                  "font-weight": "600",
                  "text-shadow": "0 1px 3px #000",
                  "line-height": "16px",
                  "border-radius": "12px",
                  "font-variant-numeric": "tabular-nums",
                  "right": "68px",
                  "bottom": "2%"
                }
              }
            ]
          },
          {
            "type": "conditional",
            "conditions": [
              {
                "condition": "state",
                "entity": "$humidity",
                "state_not": [
                  "unknown",
                  "unavailable"
                ]
              }
            ],
            "elements": [
              {
                "type": "state-label",
                "entity": "$humidity",
                "title": "Влажность воздуха",
                "tap_action": {
                  "action": "more-info"
                },
                "style": {
                  "transform": "none",
                  "color": "#fff",
                  "font-size": "13px",
                  "font-weight": "600",
                  "text-shadow": "0 1px 3px #000",
                  "line-height": "16px",
                  "border-radius": "12px",
                  "font-variant-numeric": "tabular-nums",
                  "right": "8px",
                  "bottom": "2%"
                }
              }
            ]
          }
        ]
      },
      {
        "type": "custom:ramili-talk",
        "camera": "$camera",
        "model": "$slot"
      },
      {
        "type": "glance",
        "show_name": true,
        "show_icon": true,
        "show_state": false,
        "columns": 5,
        "entities": [
          {
            "entity": "$nightlight",
            "name": "Ночник",
            "icon": "mdi:lightbulb-night-outline",
            "color": "amber",
            "tap_action": {
              "action": "toggle"
            },
            "hold_action": {
              "action": "none"
            }
          },
          {
            "entity": "$sound",
            "name": "Звук",
            "icon": "mdi:waveform",
            "color": "cyan",
            "tap_action": {
              "action": "toggle"
            },
            "hold_action": {
              "action": "more-info"
            }
          },
          {
            "entity": "$crying",
            "name": "Плач",
            "icon": "mdi:baby-face-outline",
            "color": "pink",
            "tap_action": {
              "action": "toggle"
            },
            "hold_action": {
              "action": "more-info"
            }
          },
          {
            "entity": "$motion",
            "name": "Движение",
            "icon": "mdi:motion-sensor",
            "color": "teal",
            "tap_action": {
              "action": "toggle"
            },
            "hold_action": {
              "action": "more-info"
            }
          },
          {
            "entity": "$tracking",
            "name": "Слежение",
            "icon": "mdi:target-account",
            "color": "teal",
            "tap_action": {
              "action": "toggle"
            },
            "hold_action": {
              "action": "more-info"
            }
          }
        ],
        "card_mod": {
          "style": "ha-card { overflow: hidden; }\nha-card .entities.no-header { padding: 3px 4px; display: flex; gap: 2px; flex-wrap: nowrap; }\nha-card .entities .entity { flex: 1 1 0; min-width: 0; padding: 4px 0; margin: 0; border-radius: 10px; flex-direction: column-reverse; gap: 1px; container-type: inline-size; }\nha-card .entity .name { font-size: clamp(10px, 19cqi, 12px); line-height: 15px; font-weight: 500; }\nha-card .entity state-badge { height: 28px; width: 30px; margin: 0; --mdc-icon-size: 22px; }\nha-card .entities .entity:focus:not(:focus-visible) { background: transparent; }\n{% for item in config.entities %}\n{% if is_state(item.entity, 'on') %}\nha-card .entities .entity:nth-child({{ loop.index }}) { background: rgba(0, 164, 155, .14) !important; box-shadow: inset 0 0 0 1px rgba(0, 164, 155, .28); }\n{% elif not has_value(item.entity) %}\nha-card .entities .entity:nth-child({{ loop.index }}) { opacity: .48; }\n{% endif %}\n{% endfor %}"
        }
      },
      {
        "type": "custom:ramili-ptz-controls",
        "stop": "$ptz_stop",
        "privacy": "$privacy",
        "camera": "$camera"
      },
      {
        "type": "conditional",
        "conditions": [
          {
            "condition": "state",
            "entity": "$nightlight",
            "state": "on"
          }
        ],
        "card": {
          "type": "tile",
          "entity": "$nightlight",
          "name": "$nightlight_name",
          "icon": "mdi:palette",
          "color": "amber",
          "tap_action": {
            "action": "none"
          },
          "icon_tap_action": {
            "action": "none"
          },
          "hold_action": {
            "action": "none"
          },
          "features": [
            {
              "type": "light-color",
              "controls": "hue"
            },
            {
              "type": "light-effect"
            }
          ],
          "features_position": "bottom",
          "hide_state": true,
          "card_mod": {
            "style": "ha-tile-container { --row-height: 0px; }\nha-tile-icon, ha-tile-info { display: none; }\nhui-card-features[slot=\"features\"] { padding: 5px; }\n"
          }
        }
      }
    ],
    "audio": [
      {
        "type": "heading",
        "heading": "$label",
        "heading_style": "title",
        "icon": "mdi:cctv",
        "grid_options": {
          "columns": "full",
          "rows": "auto"
        },
        "badges": [
          {
            "type": "entity",
            "entity": "$temperature",
            "show_state": true,
            "show_icon": true,
            "tap_action": {
              "action": "more-info"
            },
            "icon": "mdi:thermometer"
          },
          {
            "type": "entity",
            "entity": "$humidity",
            "show_state": true,
            "show_icon": true,
            "tap_action": {
              "action": "more-info"
            },
            "icon": "mdi:water-percent"
          }
        ]
      },
      {
        "type": "tile",
        "entity": "$lullaby",
        "name": "Колыбельная",
        "icon": "mdi:music-note",
        "color": "deep-purple",
        "tap_action": {
          "action": "more-info"
        },
        "icon_tap_action": {
          "action": "more-info"
        },
        "hold_action": {
          "action": "more-info"
        },
        "features": [
          {
            "type": "toggle"
          }
        ],
        "grid_options": {
          "columns": "full",
          "rows": "auto"
        },
        "features_position": "inline"
      },
      {
        "type": "entities",
        "show_header_toggle": false,
        "state_color": true,
        "entities": [
          {
            "entity": "$melody",
            "name": "Мелодия",
            "icon": "mdi:playlist-music"
          },
          {
            "entity": "$repeat",
            "name": "Режим воспроизведения",
            "icon": "mdi:repeat"
          }
        ],
        "grid_options": {
          "columns": "full",
          "rows": "auto"
        }
      },
      {
        "type": "tile",
        "entity": "$volume",
        "name": "Громкость",
        "icon": "mdi:volume-medium",
        "color": "teal",
        "tap_action": {
          "action": "more-info"
        },
        "icon_tap_action": {
          "action": "more-info"
        },
        "features": [
          {
            "type": "numeric-input",
            "style": "slider"
          }
        ],
        "features_position": "inline",
        "grid_options": {
          "columns": "full",
          "rows": "auto"
        }
      },
      {
        "type": "tile",
        "entity": "$nightlight",
        "name": "Ночник",
        "icon": "mdi:lightbulb-night-outline",
        "color": "amber",
        "tap_action": {
          "action": "none"
        },
        "icon_tap_action": {
          "action": "toggle"
        },
        "hold_action": {
          "action": "none"
        },
        "features": [
          {
            "type": "light-color",
            "controls": "hue"
          },
          {
            "type": "light-effect"
          }
        ],
        "grid_options": {
          "columns": "full",
          "rows": "auto"
        },
        "features_position": "bottom",
        "state_content": [
          "state"
        ],
        "card_mod": {
          "style": "hui-card-features[slot=\"features\"] { padding: 0 5px 5px; }\n"
        }
      }
    ],
    "detection": [
      {
        "type": "heading",
        "heading": "$subtitle",
        "heading_style": "title",
        "icon": "mdi:tune-variant",
        "grid_options": {
          "columns": "full",
          "rows": "auto"
        }
      },
      {
        "type": "entities",
        "show_header_toggle": false,
        "state_color": true,
        "entities": [
          {
            "entity": "$night_vision",
            "name": "Ночное видение",
            "icon": "mdi:weather-night"
          },
          {
            "entity": "$indicator",
            "name": "Индикатор камеры",
            "icon": "mdi:led-on"
          },
          {
            "entity": "$timestamp",
            "name": "Время на видео",
            "icon": "mdi:clock-outline"
          }
        ],
        "grid_options": {
          "columns": "full",
          "rows": "auto"
        }
      },
      {
        "type": "heading",
        "heading": "Обнаружение и оповещения",
        "heading_style": "subtitle",
        "icon": "mdi:motion-sensor",
        "grid_options": {
          "columns": "full",
          "rows": "auto"
        }
      },
      {
        "type": "entities",
        "show_header_toggle": false,
        "state_color": true,
        "entities": [
          {
            "entity": "$crying",
            "name": "Реакция на плач",
            "icon": "mdi:baby-face-outline"
          },
          {
            "entity": "$sound",
            "name": "Реакция на звук",
            "icon": "mdi:microphone-outline"
          },
          {
            "entity": "$sound_sensitivity",
            "name": "Чувствительность к звуку",
            "icon": "mdi:tune-vertical"
          },
          {
            "type": "divider"
          },
          {
            "entity": "$motion",
            "name": "Реакция на движение",
            "icon": "mdi:motion-sensor"
          },
          {
            "entity": "$motion_sensitivity",
            "name": "Чувствительность к движению",
            "icon": "mdi:tune-vertical"
          },
          {
            "entity": "$person_filter",
            "name": "Фильтр по людям",
            "icon": "mdi:human"
          },
          {
            "entity": "$tracking",
            "name": "Автослежение",
            "icon": "mdi:crosshairs-gps"
          }
        ],
        "grid_options": {
          "columns": "full",
          "rows": "auto"
        }
      },
      {
        "type": "heading",
        "heading": "Диагностика",
        "heading_style": "subtitle",
        "icon": "mdi:information-outline",
        "grid_options": {
          "columns": "full",
          "rows": "auto"
        }
      },
      {
        "type": "entities",
        "show_header_toggle": false,
        "state_color": true,
        "entities": [
          {
            "entity": "$onvif",
            "name": "Доступ по ONVIF",
            "icon": "mdi:video-check-outline"
          },
          {
            "entity": "$sd_status",
            "name": "Карта памяти",
            "icon": "mdi:sd"
          }
        ],
        "grid_options": {
          "columns": "full",
          "rows": "auto"
        }
      }
    ]
  },
  "VRC400": {
    "monitor": [
      {
        "type": "picture-elements",
        "camera_image": "$camera",
        "camera_view": "live",
        "aspect_ratio": "16:9",
        "elements": [
          {
            "type": "image",
            "entity": "$camera",
            "title": "$subtitle",
            "image": "data:image/svg+xml;charset=UTF-8,%3Csvg%20xmlns%3D%22http%3A%2F%2Fwww.w3.org%2F2000%2Fsvg%22%20width%3D%22384%22%20height%3D%22216%22%20viewBox%3D%220%200%20384%20216%22%3E%3Cdefs%3E%3ClinearGradient%20id%3D%22f%22%20x1%3D%220%22%20x2%3D%220%22%20y1%3D%220%22%20y2%3D%221%22%3E%3Cstop%20stop-color%3D%22%23081320%22%20stop-opacity%3D%220%22%2F%3E%3Cstop%20offset%3D%221%22%20stop-color%3D%22%2305121D%22%20stop-opacity%3D%22.85%22%2F%3E%3C%2FlinearGradient%3E%3C%2Fdefs%3E%3Crect%20y%3D%22158%22%20width%3D%22384%22%20height%3D%2258%22%20fill%3D%22url%28%23f%29%22%2F%3E%3Ctext%20x%3D%2214%22%20y%3D%22186%22%20font-size%3D%2217%22%20font-family%3D%22Roboto%2CArial%2Csans-serif%22%20font-weight%3D%22600%22%20fill%3D%22white%22%3EVRC400%3C%2Ftext%3E%3Ctext%20x%3D%2214%22%20y%3D%22205%22%20font-size%3D%2213%22%20font-family%3D%22Roboto%2CArial%2Csans-serif%22%20font-weight%3D%22500%22%20fill%3D%22%23e1eaf2%22%3E%D0%9F%D0%B5%D1%80%D0%B5%D0%BD%D0%BE%D1%81%D0%BD%D0%B0%D1%8F%3C%2Ftext%3E%3C%2Fsvg%3E",
            "aspect_ratio": "16:9",
            "tap_action": {
              "action": "more-info"
            },
            "hold_action": {
              "action": "more-info"
            },
            "style": {
              "width": "100%",
              "left": "50%",
              "top": "50%"
            }
          },
          {
            "type": "conditional",
            "conditions": [
              {
                "condition": "state",
                "entity": "$night_vision",
                "state_not": [
                  "unknown",
                  "unavailable"
                ]
              }
            ],
            "elements": [
              {
                "type": "state-label",
                "entity": "$night_vision",
                "title": "Ночное видение · нажать для смены, удерживать для выбора",
                "prefix": "ИК · ",
                "tap_action": {
                  "action": "perform-action",
                  "perform_action": "select.select_next",
                  "target": {
                    "entity_id": "$night_vision"
                  },
                  "data": {
                    "cycle": true
                  }
                },
                "style": {
                  "transform": "none",
                  "color": "#fff",
                  "font-size": "12px",
                  "font-weight": "500",
                  "text-shadow": "0 1px 3px #000",
                  "line-height": "12px",
                  "border-radius": "12px",
                  "font-variant-numeric": "tabular-nums",
                  "top": "7px",
                  "right": "8px",
                  "background": "rgba(4, 17, 26, 0.67)"
                },
                "hold_action": {
                  "action": "more-info"
                }
              }
            ]
          },
          {
            "type": "conditional",
            "conditions": [
              {
                "condition": "state",
                "entity": "$temperature",
                "state_not": [
                  "unknown",
                  "unavailable"
                ]
              }
            ],
            "elements": [
              {
                "type": "state-label",
                "entity": "$temperature",
                "title": "Температура воздуха",
                "tap_action": {
                  "action": "more-info"
                },
                "style": {
                  "transform": "none",
                  "color": "#fff",
                  "font-size": "13px",
                  "font-weight": "600",
                  "text-shadow": "0 1px 3px #000",
                  "line-height": "16px",
                  "border-radius": "12px",
                  "font-variant-numeric": "tabular-nums",
                  "right": "135px",
                  "bottom": "2%"
                }
              }
            ]
          },
          {
            "type": "conditional",
            "conditions": [
              {
                "condition": "state",
                "entity": "$humidity",
                "state_not": [
                  "unknown",
                  "unavailable"
                ]
              }
            ],
            "elements": [
              {
                "type": "state-label",
                "entity": "$humidity",
                "title": "Влажность воздуха",
                "tap_action": {
                  "action": "more-info"
                },
                "style": {
                  "transform": "none",
                  "color": "#fff",
                  "font-size": "13px",
                  "font-weight": "600",
                  "text-shadow": "0 1px 3px #000",
                  "line-height": "16px",
                  "border-radius": "12px",
                  "font-variant-numeric": "tabular-nums",
                  "right": "76px",
                  "bottom": "2%"
                }
              }
            ]
          },
          {
            "type": "conditional",
            "conditions": [
              {
                "condition": "state",
                "entity": "$battery",
                "state_not": [
                  "unknown",
                  "unavailable"
                ]
              },
              {
                "condition": "state",
                "entity": "$powered",
                "state_not": "on"
              }
            ],
            "elements": [
              {
                "type": "state-label",
                "entity": "$battery",
                "title": "Заряд",
                "tap_action": {
                  "action": "more-info"
                },
                "prefix": "🔋",
                "style": {
                  "transform": "none",
                  "color": "#fff",
                  "font-size": "13px",
                  "font-weight": "600",
                  "text-shadow": "0 1px 3px #000",
                  "line-height": "16px",
                  "border-radius": "12px",
                  "font-variant-numeric": "tabular-nums",
                  "right": "5px",
                  "bottom": "2%"
                }
              }
            ]
          },
          {
            "type": "conditional",
            "conditions": [
              {
                "condition": "state",
                "entity": "$battery",
                "state_not": [
                  "unknown",
                  "unavailable"
                ]
              },
              {
                "condition": "state",
                "entity": "$powered",
                "state": "on"
              }
            ],
            "elements": [
              {
                "type": "state-label",
                "entity": "$battery",
                "title": "Заряд · подключено внешнее питание",
                "tap_action": {
                  "action": "more-info"
                },
                "prefix": "⚡",
                "style": {
                  "transform": "none",
                  "color": "#fff",
                  "font-size": "13px",
                  "font-weight": "600",
                  "text-shadow": "0 1px 3px #000",
                  "line-height": "16px",
                  "border-radius": "12px",
                  "font-variant-numeric": "tabular-nums",
                  "right": "5px",
                  "bottom": "2%"
                }
              }
            ]
          }
        ]
      },
      {
        "type": "custom:ramili-talk",
        "camera": "$camera",
        "model": "$slot"
      },
      {
        "type": "glance",
        "show_name": true,
        "show_icon": true,
        "show_state": false,
        "columns": 4,
        "entities": [
          {
            "entity": "$nightlight",
            "name": "Ночник",
            "icon": "mdi:lightbulb-night-outline",
            "color": "amber",
            "tap_action": {
              "action": "toggle"
            },
            "hold_action": {
              "action": "none"
            }
          },
          {
            "entity": "$sound",
            "name": "Звук",
            "icon": "mdi:waveform",
            "color": "cyan",
            "tap_action": {
              "action": "toggle"
            },
            "hold_action": {
              "action": "more-info"
            }
          },
          {
            "entity": "$crying",
            "name": "Плач",
            "icon": "mdi:baby-face-outline",
            "color": "pink",
            "tap_action": {
              "action": "toggle"
            },
            "hold_action": {
              "action": "more-info"
            }
          },
          {
            "entity": "$motion",
            "name": "Движение",
            "icon": "mdi:motion-sensor",
            "color": "teal",
            "tap_action": {
              "action": "toggle"
            },
            "hold_action": {
              "action": "more-info"
            }
          }
        ],
        "card_mod": {
          "style": "ha-card { overflow: hidden; }\nha-card .entities.no-header { padding: 3px 4px; display: flex; gap: 2px; flex-wrap: nowrap; }\nha-card .entities .entity { flex: 1 1 0; min-width: 0; padding: 4px 0; margin: 0; border-radius: 10px; flex-direction: column-reverse; gap: 1px; container-type: inline-size; }\nha-card .entity .name { font-size: clamp(10px, 19cqi, 12px); line-height: 15px; font-weight: 500; }\nha-card .entity state-badge { height: 28px; width: 30px; margin: 0; --mdc-icon-size: 22px; }\nha-card .entities .entity:focus:not(:focus-visible) { background: transparent; }\n{% for item in config.entities %}\n{% if is_state(item.entity, 'on') %}\nha-card .entities .entity:nth-child({{ loop.index }}) { background: rgba(0, 164, 155, .14) !important; box-shadow: inset 0 0 0 1px rgba(0, 164, 155, .28); }\n{% elif not has_value(item.entity) %}\nha-card .entities .entity:nth-child({{ loop.index }}) { opacity: .48; }\n{% endif %}\n{% endfor %}"
        }
      },
      {
        "type": "conditional",
        "conditions": [
          {
            "condition": "state",
            "entity": "$nightlight",
            "state": "on"
          }
        ],
        "card": {
          "type": "tile",
          "entity": "$nightlight",
          "name": "$nightlight_name",
          "icon": "mdi:palette",
          "color": "amber",
          "tap_action": {
            "action": "none"
          },
          "icon_tap_action": {
            "action": "none"
          },
          "hold_action": {
            "action": "none"
          },
          "features": [
            {
              "type": "light-color",
              "controls": "hue"
            },
            {
              "type": "light-effect"
            }
          ],
          "features_position": "bottom",
          "hide_state": true,
          "card_mod": {
            "style": "ha-tile-container { --row-height: 0px; }\nha-tile-icon, ha-tile-info { display: none; }\nhui-card-features[slot=\"features\"] { padding: 5px; }\n"
          }
        }
      }
    ],
    "audio": [
      {
        "type": "heading",
        "heading": "$label",
        "heading_style": "title",
        "icon": "mdi:video-wireless-outline",
        "grid_options": {
          "columns": "full",
          "rows": "auto"
        },
        "badges": [
          {
            "type": "entity",
            "entity": "$temperature",
            "icon": "mdi:thermometer",
            "show_state": true,
            "show_icon": true,
            "tap_action": {
              "action": "more-info"
            }
          },
          {
            "type": "entity",
            "entity": "$humidity",
            "icon": "mdi:water-percent",
            "show_state": true,
            "show_icon": true,
            "tap_action": {
              "action": "more-info"
            }
          }
        ]
      },
      {
        "type": "tile",
        "entity": "$lullaby",
        "name": "Колыбельная",
        "icon": "mdi:music-note",
        "color": "deep-purple",
        "tap_action": {
          "action": "more-info"
        },
        "icon_tap_action": {
          "action": "more-info"
        },
        "hold_action": {
          "action": "more-info"
        },
        "features": [
          {
            "type": "toggle"
          }
        ],
        "grid_options": {
          "columns": "full",
          "rows": "auto"
        },
        "features_position": "inline"
      },
      {
        "type": "entities",
        "show_header_toggle": false,
        "state_color": true,
        "entities": [
          {
            "entity": "$melody",
            "name": "Мелодия",
            "icon": "mdi:playlist-music"
          },
          {
            "entity": "$repeat",
            "name": "Режим воспроизведения",
            "icon": "mdi:repeat"
          }
        ],
        "grid_options": {
          "columns": "full",
          "rows": "auto"
        }
      },
      {
        "type": "tile",
        "entity": "$volume",
        "name": "Громкость",
        "icon": "mdi:volume-medium",
        "color": "teal",
        "tap_action": {
          "action": "more-info"
        },
        "icon_tap_action": {
          "action": "more-info"
        },
        "features": [
          {
            "type": "numeric-input",
            "style": "slider"
          }
        ],
        "features_position": "inline",
        "grid_options": {
          "columns": "full",
          "rows": "auto"
        }
      },
      {
        "type": "tile",
        "entity": "$nightlight",
        "name": "Ночник",
        "icon": "mdi:lightbulb-night-outline",
        "color": "amber",
        "tap_action": {
          "action": "none"
        },
        "icon_tap_action": {
          "action": "toggle"
        },
        "hold_action": {
          "action": "none"
        },
        "features": [
          {
            "type": "light-color",
            "controls": "hue"
          },
          {
            "type": "light-effect"
          }
        ],
        "grid_options": {
          "columns": "full",
          "rows": "auto"
        },
        "features_position": "bottom",
        "state_content": [
          "state"
        ],
        "card_mod": {
          "style": "hui-card-features[slot=\"features\"] { padding: 0 5px 5px; }\n"
        }
      }
    ],
    "detection": [
      {
        "type": "heading",
        "heading": "$subtitle",
        "heading_style": "title",
        "icon": "mdi:tune-variant",
        "grid_options": {
          "columns": "full",
          "rows": "auto"
        }
      },
      {
        "type": "entities",
        "show_header_toggle": false,
        "state_color": true,
        "entities": [
          {
            "entity": "$night_vision",
            "name": "Ночное видение",
            "icon": "mdi:weather-night"
          },
          {
            "entity": "$indicator",
            "name": "Индикатор камеры",
            "icon": "mdi:led-on"
          },
          {
            "entity": "$timestamp",
            "name": "Время на видео",
            "icon": "mdi:clock-outline"
          }
        ],
        "grid_options": {
          "columns": "full",
          "rows": "auto"
        }
      },
      {
        "type": "heading",
        "heading": "Обнаружение и оповещения",
        "heading_style": "subtitle",
        "icon": "mdi:motion-sensor",
        "grid_options": {
          "columns": "full",
          "rows": "auto"
        }
      },
      {
        "type": "entities",
        "show_header_toggle": false,
        "state_color": true,
        "entities": [
          {
            "entity": "$crying",
            "name": "Реакция на плач",
            "icon": "mdi:baby-face-outline"
          },
          {
            "entity": "$sound",
            "name": "Реакция на звук",
            "icon": "mdi:microphone-outline"
          },
          {
            "entity": "$sound_sensitivity",
            "name": "Чувствительность к звуку",
            "icon": "mdi:tune-vertical"
          },
          {
            "type": "divider"
          },
          {
            "entity": "$motion",
            "name": "Реакция на движение",
            "icon": "mdi:motion-sensor"
          },
          {
            "entity": "$motion_sensitivity",
            "name": "Чувствительность к движению",
            "icon": "mdi:tune-vertical"
          },
          {
            "entity": "$person_filter",
            "name": "Фильтр по людям",
            "icon": "mdi:human"
          }
        ],
        "grid_options": {
          "columns": "full",
          "rows": "auto"
        }
      },
      {
        "type": "heading",
        "heading": "Питание и диагностика",
        "heading_style": "subtitle",
        "icon": "mdi:power-plug-outline",
        "grid_options": {
          "columns": "full",
          "rows": "auto"
        }
      },
      {
        "type": "entities",
        "show_header_toggle": false,
        "state_color": true,
        "entities": [
          {
            "entity": "$battery",
            "name": "Заряд батареи",
            "icon": "mdi:battery"
          },
          {
            "entity": "$powered",
            "name": "Внешнее питание",
            "icon": "mdi:power-plug"
          },
          {
            "entity": "$threshold",
            "name": "Порог разряда",
            "icon": "mdi:battery-alert-variant-outline",
            "type": "simple-entity",
            "tap_action": {
              "action": "more-info"
            }
          },
          {
            "entity": "$onvif",
            "name": "Доступ по ONVIF",
            "icon": "mdi:video-check-outline"
          },
          {
            "entity": "$sd_status",
            "name": "Карта памяти",
            "icon": "mdi:sd"
          }
        ],
        "grid_options": {
          "columns": "full",
          "rows": "auto"
        }
      }
    ]
  }
};
  const isSlot = key => typeof key === "string" && /^(?:RV100|VRC400)(?:_(?:[2-9]|[1-9]\d+))?$/.test(key);
  const label = model => model.replace("_", " №");
  // Keep the original pairs side by side, including sparse and multi-digit slots.
  function slots(mapping) {
    return Object.keys(mapping).filter(key => isSlot(key) && mapping[key]?.camera).sort((a,b) => {
      const [m, i="1"] = a.split("_"), [n, j="1"] = b.split("_");
      return i.length - j.length || i.localeCompare(j) || m.localeCompare(n);
    });
  }
  const english = ha => (ha?.language || ha?.config?.language || "ru").split("-")[0] !== "ru";
  const ptzField = {RV100:"ptz_script", RV100_2:"ptz_script_2"};

  // Lovelace may load the optional PTZ resource after the first dashboard render.
  const ptzTags = ["ramili-ptz-controls", "ramili-ptz-overlay"];
  const waitingForPtz = new Set();
  Promise.all(ptzTags.map(tag => customElements.whenDefined(tag))).then(() => {
    for (const panel of [...waitingForPtz]) panel.load();
  });

  function expand(value, ids) {
    if (typeof value === "string" && /^\$[a-z_]+$/.test(value)) {
      return ids[value.slice(1)] || null;
    }
    if (typeof value === "string" && value.startsWith("data:image/svg+xml") && ids.slot?.includes("_")) {
      // Only fixed slot labels go in the bundled video overlay.
      return value.replace(ids.slot.split("_")[0], encodeURIComponent(ids.label));
    }
    if (Array.isArray(value)) return value.map(v => expand(v, ids)).filter(v => v != null);
    if (!value || typeof value !== "object") return value;
    const out = {};
    if (ptzTags.some(tag => value.type === "custom:" + tag)) {
      if (!ids.pad) return null;
      Object.assign(out, ids.pad);
    }
    for (const [k,v] of Object.entries(value)) {
      const field = expand(v, ids);
      if (field == null && v != null) return null;
      if (Array.isArray(field) && field.length < v.length &&
          (k === "conditions" || k === "elements" && !field.length)) return null;
      out[k] = field;
    }
    if (out.entities) {
      out.entities = out.entities.filter((v,i,a) => v.type !== "divider" ||
        (i > 0 && i < a.length - 1 && a[i-1].type !== "divider"));
      if (!out.entities.length) return null;
    }
    return out;
  }

  function presetCard(ids, tokens) {
    // Keep the state condition on the card after loading the saved positions,
    // so enabling privacy later also removes the controls.
    return {
      type:"conditional", conditions:[
        {condition:"state",entity:ids.privacy,state:"off"},
        {condition:"state",entity:ids.camera,state_not:["unknown","unavailable"]}
      ],
      card:{type:"grid", square:false, columns:3, cards:tokens.map((preset, i) => ({
        type:"button", name:"Позиция " + (i + 1), show_icon:false,
        hold_action:{action:"none"}, double_tap_action:{action:"none"},
        tap_action:{
          action:"perform-action", perform_action:"onvif.ptz",
          target:{entity_id:ids.camera}, data:{move_mode:"GotoPreset", preset},
          confirmation:{text:"Повернуть " + ids.label + " в позицию " + (i + 1) + " (" + preset + ")?"}
        }
      }))}
    };
  }

  // Before playback edit the per-camera default. During playback change only this run.
  class LullabyTimer extends HTMLElement {
    constructor() {
      super();
      this.generation = 0;
      this.attachShadow({mode:"open"}).innerHTML = `
        <style>
          :host{display:block;min-width:0;container-type:inline-size}
          [hidden]{display:none!important}
          ha-card{display:block;padding:9px 12px;color:var(--primary-text-color);font-size:14px}
          :host([inline]) ha-card{padding:0 0 4px;box-shadow:none;background:none;border:0}
          :host([inline]) ha-icon{display:none}
          :host([inline]) strong{font-size:14px}
          header,form{display:flex;align-items:center;gap:10px;min-height:36px}
          ha-icon{display:grid;place-items:center;flex:none;width:36px;height:36px;border-radius:50%;
            background:var(--secondary-background-color);color:var(--secondary-text-color);--mdc-icon-size:20px}
          .active ha-icon,button,.active #status{color:var(--primary-color);
            color:color-mix(in srgb,var(--primary-color) 66%,var(--primary-text-color))}
          .active ha-icon,button{background:var(--secondary-background-color);
            background:color-mix(in srgb,var(--primary-color) 12%,transparent)}
          strong{display:block;font-weight:500;line-height:20px}
          #status{font-size:12px;line-height:16px;color:var(--secondary-text-color);font-variant-numeric:tabular-nums}
          .active #status{font-weight:500}
          #presets{display:grid;grid-template-columns:repeat(4,1fr);gap:5px}
          #presets,form{margin-top:8px}
          button,input{box-sizing:border-box;min-width:0;border:none;border-radius:10px;font:inherit;
            font-size:13px;font-weight:500;min-height:38px;touch-action:manipulation}
          button{padding:0 6px;cursor:pointer}
          button:focus-visible,input:focus-visible{outline:2px solid var(--primary-color);outline-offset:1px}
          button:active{background:var(--primary-color);color:var(--text-primary-color)}
          button[aria-pressed=true]{background:var(--primary-color);color:var(--text-primary-color,#fff)}
          button:disabled{opacity:.55;cursor:default}
          #cancel,#retry{margin-inline-start:auto;flex:none;font-size:13px;background:none}
          form{gap:6px}
          input{flex:1;background:var(--secondary-background-color);color:inherit;text-align:center;font-size:16px}
          #back{min-width:36px;font-size:20px;color:var(--secondary-text-color);background:none}
          @container (max-width:330px){ha-icon{display:none}}
          @container (max-width:260px){
            ha-card{padding:8px}ha-icon{display:none}header{gap:4px}#presets{gap:4px}
            button{padding:0 2px;font-size:12px}
          }
          @container (max-width:212px){
            #presets{grid-template-columns:repeat(2,1fr)}header,form{flex-wrap:wrap}input{min-width:54px}
          }
        </style>
        <ha-card>
          <header>
            <ha-icon icon="mdi:timer-outline"></ha-icon>
            <div><strong></strong><div id="status" role="timer"></div></div>
            <button type="button" id="cancel" hidden></button>
            <button type="button" id="retry" hidden></button>
          </header>
          <div id="presets" hidden>
            <button type="button" data-min="15"></button><button type="button" data-min="30"></button>
            <button type="button" data-min="60"></button><button type="button" id="custom"></button>
          </div>
          <form hidden>
            <input type="number" inputmode="numeric" min="1" max="180" required placeholder="1–180">
            <span></span><button type="submit"></button><button type="button" id="back">×</button>
          </form>
        </ha-card>`;
      this.$ = query => this.shadowRoot.querySelector(query);
      this.form = this.$("form");
      this.input = this.$("input");
      this.$("#presets").onclick = e => {
        if (e.target.dataset.min) this.request(Number(e.target.dataset.min));
      };
      this.$("#custom").onclick = () => {
        this.editing = true;
        this.input.value = this.state === "off" && this.defaultMinutes ? this.defaultMinutes : "";
        this.paint();
        this.input.focus();
        this.input.select();
      };
      this.form.onsubmit = e => {
        e.preventDefault();
        if (this.form.checkValidity()) this.request(this.input.valueAsNumber);
      };
      this.$("#back").onclick = () => {this.editing = false; this.paint();};
      this.$("#cancel").onclick = () => this.request(0);
      this.$("#retry").onclick = () => this.request();
      this.refresh = () => this.reset();
      this.offline = () => this.reset(true);
    }

    getCardSize() { return 2; }
    getGridOptions() { return {columns:"full",rows:"auto"}; }
    setConfig({model, camera, entity}) {
      if (!isSlot(model) || typeof camera !== "string" || typeof entity !== "string" ||
          !/^camera\.[a-z0-9_]+$/.test(camera) || !/^switch\.[a-z0-9_]+$/.test(entity))
        throw Error("Ramili · model, camera, entity");
      if (this.cfg?.model === model && this.cfg.camera === camera && this.cfg.entity === entity) return;
      this.cfg = {model, camera, entity};
      this.reset();
    }

    set hass(value) {
      const reconnect = this.ha?.connection !== value?.connection || this.ha?.user?.id !== value?.user?.id;
      const language = english(this.ha) !== english(value);
      this.ha = value;
      if (reconnect) this.watch();
      if (reconnect || this.playback() !== this.state) this.reset();
      else if (language) this.paint();
    }

    connectedCallback() {
      document.addEventListener("visibilitychange", this.refresh);
      this.watch();
      this.reset();
    }
    disconnectedCallback() {
      document.removeEventListener("visibilitychange", this.refresh);
      this.watch(true);
      this.reset(true);
    }
    watch(stop = false) {
      this.conn?.removeEventListener?.("ready", this.refresh);
      this.conn?.removeEventListener?.("disconnected", this.offline);
      this.conn = !stop && this.isConnected ? this.ha?.connection : null;
      this.conn?.addEventListener?.("ready", this.refresh);
      this.conn?.addEventListener?.("disconnected", this.offline);
    }

    playback() {
      if (!this.isConnected || !this.cfg || !this.ha?.callWS || document.hidden ||
          this.ha.connected === false || this.conn?.connected === false) return "";
      const item = this.ha.states?.[this.cfg.entity];
      return !item?.attributes?.restored && ["on","off"].includes(item?.state) ? item.state : "";
    }
    inEditor() {
      for (let n=this; n; n=n.getRootNode()?.host) {
        if (n.preview === true || n.editMode === true || /(?:dialog-edit-card|card-preview|element-editor)/.test(n.localName)) return true;
      }
      return false;
    }
    reset(disconnected = false) {
      ++this.generation;
      clearTimeout(this.poll);
      clearInterval(this.clock);
      this.state = disconnected ? "" : this.playback();
      this.editing = this.pending = this.error = false;
      this.deadline = this.defaultMinutes = null;
      this.input.value = "";
      if (this.state && !this.inEditor()) this.request();
      else this.paint();
    }

    async request(minutes) {
      const write = minutes !== undefined;
      if (this.inEditor() || !this.state || this.state !== this.playback()) return;
      // A tap wins over a background read, but never submit the same edit twice.
      if (this.pending && (!write || this.pending === "write")) return;
      const automatic = this.state === "off";
      if (write && (this.deadline == null || !Number.isInteger(minutes) ||
          minutes < 0 || minutes > (automatic ? 720 : 180))) return;
      clearTimeout(this.poll);
      const id = ++this.generation;
      const msg = {type:"ramili_talk/lullaby_timer", ...this.cfg};
      if (write) msg[automatic ? "default_minutes" : "minutes"] = minutes;
      this.pending = write ? "write" : "read";
      this.error = false;
      if (write || this.deadline == null) this.paint();
      try {
        const data = await this.ha.callWS(msg);
        if (id !== this.generation) return;
        if (!Number.isInteger(data.remaining) || data.remaining < 0 ||
            !Number.isInteger(data.default_minutes) || data.default_minutes < 0 ||
            data.default_minutes > 720 || (write && automatic && data.default_minutes !== minutes)) throw Error();
        this.deadline = !automatic && data.remaining ? Date.now() + data.remaining * 1000 : 0;
        this.defaultMinutes = data.default_minutes;
        if (write) this.editing = false;
      } catch {
        if (id !== this.generation) return;
        this.error = true;
        this.editing = false;
        this.deadline = null;
      }
      if (id !== this.generation) return;
      this.pending = false;
      clearInterval(this.clock);
      this.paint();
      // Count down locally. Poll only while playing to pick up other phones.
      if (this.deadline) this.clock = setInterval(() => this.tick(), 1000);
      if (this.state === "on") this.poll = setTimeout(() => this.request(), 20000);
    }

    tick() {
      const seconds = Math.max(0, Math.ceil((this.deadline - Date.now()) / 1000));
      const en = english(this.ha);
      const parts = [Math.floor(seconds / 60) % 60, seconds % 60];
      if (seconds >= 3600) parts.unshift(Math.floor(seconds / 3600));
      this.$("#status").textContent = seconds
        ? (en ? "Remaining " : "Осталось ") + parts.map(v => String(v).padStart(2,"0")).join(":")
        : (en ? "Checking…" : "Проверка…");
      if (!seconds) {
        clearInterval(this.clock);
        this.request();
      }
    }

    paint() {
      const en = english(this.ha);
      const unit = en ? "min" : "мин";
      const preview = this.inEditor();
      const ready = !preview && this.deadline != null;
      const playing = ready && this.state === "on";
      const automatic = ready && this.state === "off";
      const active = playing && !!this.deadline;
      const preset = automatic && !!this.defaultMinutes;
      this.$("ha-card").classList.toggle("active", active || preset);
      this.$("strong").textContent = this.hasAttribute("inline")
        ? (en ? "Timer" : "Таймер") : (en ? "Sleep timer" : "Таймер колыбельной");
      if (active) this.tick();
      else this.$("#status").textContent =
        preview ? (en ? "Preview" : "Просмотр") :
        !this.state ? (en ? "Unavailable" : "Недоступно") :
        this.error ? (en ? "Check connection and access" : "Проверьте связь и доступ") :
        this.pending === "write" ? (en ? "Saving…" : "Сохранение…") :
        !ready ? (en ? "Checking…" : "Проверка…") :
        playing ? (en ? "This playback only" : "Только на этот раз") :
        preset ? (en ? "Each time · " : "При каждом включении · ") + this.defaultMinutes + " " + unit :
        (en ? "No timer on start" : "При включении — без таймера");
      this.$("#cancel").hidden = !(active || preset) || this.editing;
      this.$("#cancel").textContent = automatic ? (en ? "No timer" : "Без таймера") : (en ? "Cancel" : "Отменить");
      this.$("#cancel").title = automatic
        ? (en ? "Disable automatic shutoff" : "Не выключать автоматически")
        : (en ? "Cancel timer and keep playing" : "Снять таймер и продолжить воспроизведение");
      this.$("#retry").hidden = !this.error;
      this.$("#retry").textContent = en ? "Retry" : "Повторить";
      this.$("#presets").hidden = !ready || this.editing;
      this.form.hidden = !ready || !this.editing;
      for (const btn of this.shadowRoot.querySelectorAll("[data-min]")) {
        btn.textContent = btn.dataset.min + " " + unit;
        if (automatic) btn.setAttribute("aria-pressed", String(Number(btn.dataset.min) === this.defaultMinutes));
        else btn.removeAttribute("aria-pressed");
      }
      this.$("#custom").textContent = en ? "Custom" : "Свой";
      this.$("span").textContent = unit;
      this.input.max = automatic ? "720" : "180";
      this.input.placeholder = "1–" + this.input.max;
      this.input.setAttribute("aria-label", (en ? "Minutes, 1 to " : "Минуты от 1 до ") + this.input.max);
      this.$("[type=submit]").textContent = en ? "Set timer" : "Задать";
      this.$("#back").setAttribute("aria-label", en ? "Back" : "Назад");
      for (const btn of this.shadowRoot.querySelectorAll("button")) btn.disabled = this.pending === "write";
      const configuring = automatic && (this.editing || this.pending === "write");
      if (this.configuring !== configuring) {
        this.configuring = configuring;
        if (this.isConnected) this.onEditingChange?.();
      }
    }
  }
  customElements.define("ramili-lullaby-timer", LullabyTimer);

  function addAudioControls(cards, ids, graphs, en) {
    const tile = cards.findIndex(c => c.type === "tile" && c.entity === ids.lullaby);
    if (tile >= 0 && ids.lullaby) {
      cards.splice(tile + 1, 0, {
        type:"custom:ramili-lullaby-timer", model:ids.slot, camera:ids.camera, entity:ids.lullaby
      });
    }
    if (!graphs) return;
    const sensors = [];
    for (const [key, name] of [["temperature",en ? "Temperature" : "Температура"],
                               ["humidity",en ? "Humidity" : "Влажность"]]) {
      const entity = graphs[key] || ids[key];
      if (entity) sensors.push({type:"sensor", entity, name, graph:"line", detail:1, hours_to_show:24});
    }
    if (sensors.length) cards.splice(1, 0, {type:"horizontal-stack", cards:sensors});
  }

  const editorFields = [
    {name:"view", required:true, selector:{select:{mode:"dropdown",options:[
      {value:"monitor",label:"Монитор"}, {value:"settings",label:"Настройки"}
    ]}}},
    {name:"live", selector:{boolean:{}}},
    {name:"climate_graphs", selector:{boolean:{}}},
    ...Object.values(ptzField).map(name => ({name, selector:{entity:{filter:[{domain:"script"}]}}}))
  ];
  const labels = {
    view:"Вид", model:"Камера", live:"Показывать живое видео", climate_graphs:"Графики температуры и влажности",
    ptz_script:"Сценарий поворота RV100", ptz_script_2:"Сценарий поворота RV100 №2"
  };
  class RamiliPanelEditor extends HTMLElement {
    constructor() {
      super();
      this.form = document.createElement("ha-form");
      this.choices = [];
      this.generation = 0;
      this.reload = () => this.fetchSlots();
      this.form.computeLabel = field => field.name === "climate_graphs" && english(this.ha)
        ? "Temperature and humidity graphs" : labels[field.name];
      this.form.computeHelper = field => {
        if (field.name === "climate_graphs") return english(this.ha)
          ? "Last 24 hours. Choose sensors under Monitoring and timers."
          : "За 24 часа. Датчики можно выбрать в разделе «Контроль и таймеры».";
        return field.name.startsWith("ptz_script")
          ? "Очистите поле, чтобы перейти на встроенное управление поворотом." : "";
      };
      this.form.addEventListener("value-changed", event => {
        event.stopPropagation();
        const data = event.detail.value;
        if (!data || !this.config) return;
        // Keep visibility, grid settings and any manually configured keys.
        const next = {...this.config, view:data.view || "monitor"};
        if (isSlot(data.model)) next.model = data.model;
        else if (data.model === "all") delete next.model;
        if (this.data.view === "monitor") {
          if (data.live === false) next.live = false;
          else delete next.live;
          for (const {name} of this.form.schema) {
            if (!name.startsWith("ptz_script")) continue;
            if (data[name]) next[name] = data[name];
            else delete next[name];
          }
        } else if (data.climate_graphs === true) next.climate_graphs = true;
        else delete next.climate_graphs;
        this.setConfig(next);
        this.dispatchEvent(new CustomEvent("config-changed", {
          detail:{config:next}, bubbles:true, composed:true
        }));
      });
      this.attachShadow({mode:"open"}).append(this.form);
    }
    set hass(value) {
      const changed = this.ha?.connection !== value?.connection || this.ha?.user?.id !== value?.user?.id;
      this.ha = this.form.hass = value;
      if (changed) {
        this.choices = [];
        if (this.config) this.setConfig(this.config);
        this.watch();
      }
    }
    connectedCallback() { this.watch(); }
    disconnectedCallback() { this.watch(true); }
    watch(stop = false) {
      this.conn?.removeEventListener?.("ready", this.reload);
      this.conn = !stop && this.isConnected && this.ha?.connection;
      ++this.generation;
      if (this.conn) {
        this.conn.addEventListener?.("ready", this.reload);
        this.fetchSlots();
      }
    }
    async fetchSlots() {
      const id = ++this.generation;
      try {
        const mapping = await this.ha.callWS({type:"ramili_talk/panel"});
        if (id !== this.generation) return;
        this.choices = slots(mapping);
        if (this.config) this.setConfig(this.config);
      } catch {
        // Never replace a saved camera with "all" on a transient connection error.
      }
    }
    setConfig(config) {
      this.config = config;
      this.data = {view:config.view || "monitor", model:config.model || "all",
        live:config.live !== false, climate_graphs:config.climate_graphs === true,
        ptz_script:config.ptz_script, ptz_script_2:config.ptz_script_2};
      const choices = [...this.choices];
      if (isSlot(config.model) && !choices.includes(config.model)) choices.push(config.model);
      const fields = editorFields.filter(({name}) => {
        if (name === "view") return true;
        if (this.data.view === "settings") return name === "climate_graphs";
        // Only existing cards with an explicit script need the legacy selector.
        return name === "live" || (config[name] &&
          (this.data.model === "all" || ptzField[this.data.model] === name));
      });
      const key = JSON.stringify([choices, fields.map(f => f.name)]);
      if (key !== this.schemaKey) {
        this.schemaKey = key;
        fields.splice(1,0,{name:"model",required:true,selector:{select:{mode:"dropdown",options:[
          {value:"all",label:"Все подключённые"}, ...choices.map(value => ({value,label:label(value)}))
        ]}}});
        this.form.schema = fields;
      }
      this.form.data = this.data;
    }
  }
  customElements.define(TAG + "-editor",RamiliPanelEditor);

  class RamiliPanel extends HTMLElement {
    static async getConfigElement() {
      // HA loads its form controls lazily on the first dashboard edit.
      if (!customElements.get("ha-form")) {
        const helpers = await window.loadCardHelpers();
        const card = helpers.createCardElement({type:"entities",entities:[]});
        await card.constructor.getConfigElement?.();
      }
      return document.createElement(TAG + "-editor");
    }
    static getStubConfig() { return {view: "monitor"}; }
    getGridOptions() { return {columns: "full", rows: "auto"}; }
    getCardSize() { return this.config?.view === "settings" ? 18 : 8; }
    constructor() {
      super();
      this.attachShadow({mode: "open"});
      this.childrenHA = [];
      this.pending = [];
      this.generation = 0;
      this.retry = () => this.load();
      this.offline = () => this.clear("Home Assistant недоступен.");
    }

    setConfig(config) {
      const view = config.view || "monitor";
      if (!["monitor", "settings"].includes(view) ||
          (config.model && !isSlot(config.model))) {
        throw Error("Выберите monitor или settings и модель RV100 или VRC400.");
      }
      for (const [key, domain] of [["ptz_script","script"],["ptz_script_2","script"],["notifications","input_select"]]) {
        if (config[key] && !new RegExp("^"+domain+"[.][a-z0-9_]+$").test(config[key])) {
          throw Error("Проверьте поле " + key);
        }
      }
      this.config = {...config,view};
      this.load();
    }

    set hass(value) {
      const changed = this.ha?.connection !== value?.connection ||
        this.ha?.user?.id !== value?.user?.id;
      this.ha = value;
      if (changed) {
        this.watch();
        this.load();
      } else {
        for (const card of this.childrenHA) card.hass = value;
        if (this.pending.length) {
          this.pending = this.pending.filter(({entity, mount}) => {
            if (!value?.states?.[entity]) return true;
            mount();
            return false;
          });
        }
      }
    }

    connectedCallback() { this.watch(); this.load(); }
    disconnectedCallback() { this.watch(true); this.clear(); }

    watch(stop = false) {
      this.conn?.removeEventListener?.("ready",this.retry);
      this.conn?.removeEventListener?.("disconnected",this.offline);
      this.unsubscribe?.();
      this.unsubscribe = null;
      this.conn = !stop && this.isConnected ? this.ha?.connection : null;
      this.conn?.addEventListener?.("ready",this.retry);
      this.conn?.addEventListener?.("disconnected",this.offline);
      if (!this.conn?.subscribeMessage) return;
      // Reload the selected cameras when the config entry is reconfigured
      // while this dashboard stays open. Do not retain old controls.
      let active = true;
      const subscription = this.conn.subscribeMessage(event => {
        if (!active || event?.item?.url?.split("?")[0] !== "/ramili_talk/panel.js") return;
        if (event.change_type === "removed") this.clear("Интеграция «Видеоняни Ramili» недоступна.");
        if (event.change_type === "added") this.load();
      }, {type:"frontend/subscribe_extra_js"}).catch(() => undefined);
      this.unsubscribe = () => {
        active = false;
        subscription.then(stop => stop?.()).catch(() => {});
      };
    }

    clear(message) {
      waitingForPtz.delete(this);
      ++this.generation;
      this.childrenHA = [];
      this.pending = [];
      this.shadowRoot.replaceChildren();
      if (!message) return;
      const p = document.createElement("p");
      p.textContent = message + " ";
      const btn = document.createElement("button");
      btn.textContent = "Обновить";
      btn.onclick = this.retry;
      p.append(btn);
      this.shadowRoot.append(p);
    }

    async load() {
      this.clear();
      if (!this.isConnected || !this.ha || !this.config) return;
      const id = this.generation;
      try {
        const [mapping, helpers] = await Promise.all([
          this.ha.callWS({type:"ramili_talk/panel"}), window.loadCardHelpers()
        ]);
        if (id !== this.generation) return;
        const cfg = this.config;
        const available = slots(mapping);
        const chosen = available.filter(m => !cfg.model || m === cfg.model);
        const multiplePads = available.filter(m => m.startsWith("RV100")).length > 1;
        if (!chosen.length) return this.clear("Выберите доступную камеру в настройках «Видеоняни Ramili».");
        const style = document.createElement("style");
        style.textContent = ":host{display:block;min-width:0}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,324px),1fr));gap:12px;align-items:start}.grid>*{min-width:0}.wide{grid-column:1/-1}";
        const grid = document.createElement("div");
        grid.className = "grid";
        let waiting;
        if (!chosen.some(m => this.ha.states[mapping[m].camera])) {
          waiting = document.createElement("p");
          waiting.textContent = "Ожидаем данные камер от Home Assistant…";
          grid.append(waiting);
        }
        const append = (spec,wide=false,entity) => {
          if (!spec || (spec.type === "vertical-stack" && !spec.cards.length)) return;
          // Registry IDs can arrive before the first state update. Reserve the
          // position so a late camera or selector never restarts an active feed.
          const slot = document.createComment("ramili");
          grid.append(slot);
          const mount = () => {
            const card = helpers.createCardElement(spec);
            if (wide) card.classList.add("wide");
            else waiting?.remove();
            card.hass = this.ha;
            this.childrenHA.push(card);
            slot.replaceWith(card);
          };
          if (entity && !this.ha.states[entity]) this.pending.push({entity, mount});
          else mount();
        };
        if (cfg.view === "monitor") {
          append(layout.heading,true);
          // A configured Ramili mode takes precedence over the optional legacy helper.
          const alerts = mapping.notifications || cfg.notifications;
          if (alerts) append(expand(layout.selector, {alerts}),true,alerts);
        }
        for (const part of cfg.view === "monitor" ? ["monitor"] : ["audio","detection"]) {
          for (const slot of chosen) {
            const model = slot.split("_")[0];
            const name = label(slot);
            const room = model === "RV100" ? "Детская" : "Переносная";
            const ids = {...mapping[slot], slot, label:name,
              subtitle:name + " · " + room, nightlight_name:"Ночник · " + name};
            let mismatch = false;
            if (model === "RV100" && part === "monitor") {
              const script = ptzField[slot] && cfg[ptzField[slot]];
              // No fallback to the first camera's script, even if it is the
              // only one visible to this user.
              const strict = slot !== "RV100" || multiplePads || "ptz_scripts" in ids;
              if (script && strict && !ids.ptz_scripts?.includes(script)) mismatch = true;
              else if (script || (Array.isArray(mapping.ptz) && mapping.ptz.includes(slot))) {
                if (ptzTags.every(tag => customElements.get(tag))) ids.pad = script ? {script} : {model:slot};
                else waitingForPtz.add(this);
              }
            }
            const cards = expand(layout[model][part],ids);
            if (part === "audio") addAudioControls(cards, ids,
              cfg.climate_graphs === true && (mapping.climate_graphs?.[slot] || {}), english(this.ha));
            if (mismatch) cards.push({type:"markdown",
              content:"Проверьте сценарий поворота и кнопку остановки для " + name + "."});
            const tokens = mapping.presets?.[slot];
            if (part === "monitor" && model === "RV100" && ids.privacy &&
                Array.isArray(tokens) && tokens.length) cards.push(presetCard(ids, tokens));
            if (cfg.live === false) {
              for (const card of cards) if (card.type === "picture-elements") card.camera_view = "auto";
            }
            append({type:"vertical-stack",cards},false,ids.camera);
          }
        }
        this.shadowRoot.append(style,grid);
      } catch {
        if (this.generation === id) this.clear("Проверьте подключение «Видеоняни Ramili» и права доступа.");
      }
    }
  }

  customElements.define(TAG,RamiliPanel);
  window.customCards = window.customCards || [];
  window.customCards.push({type:TAG, name:"Ramili · Видеоняни",
    description:"Видео, рация и настройки камер RV100 и VRC400.", preview:false});
})();
