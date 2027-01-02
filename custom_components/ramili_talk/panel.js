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
            "image": "$overlay",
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
            "image": "$overlay",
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
  const label = (model, name, en = false) => typeof name === "string" && name.trim() && name !== model
    ? name.trim() : model.replace("_", en ? " #" : " №");
  const cameraId = value => typeof value === "string" && /^camera\.[a-z0-9_]+$/.test(value);
  // Keep the original pairs side by side, including sparse and multi-digit slots.
  function slots(mapping) {
    const keys = Object.keys(mapping).filter(key => isSlot(key) &&
      (mapping[key]?.video_disabled === true || cameraId(mapping[key]?.camera)));
    // A disabled slot deliberately has no entity ID, even with several cameras.
    const cameras = keys.map(key => mapping[key].video_disabled === true ? key : mapping[key].camera);
    return keys.filter((_, i) => cameras.indexOf(cameras[i]) === cameras.lastIndexOf(cameras[i])).sort((a,b) => {
      const [m, i="1"] = a.split("_"), [n, j="1"] = b.split("_");
      return i.length - j.length || i.localeCompare(j) || m.localeCompare(n);
    });
  }
  const english = ha => !/^ru(?:-|$)/i.test(ha?.language || ha?.locale?.language || ha?.config?.language || "");
  const appEnglish = () => english(document.querySelector?.("home-assistant")?.hass ??
    {language:document.documentElement?.lang || globalThis.navigator?.language});

  // Translate only static layout text, before expanding any user-controlled values.
  const captions = {
    "Камеры · Видеоняни": "Cameras · Baby monitors",
    "Уведомления и вызов": "Alerts and calls",
    "Ночное видение · нажать для смены, удерживать для выбора": "Night vision · tap to cycle, hold to choose",
    "ИК · ": "IR · ",
    "Температура воздуха": "Temperature",
    "Влажность воздуха": "Humidity",
    "Ночник": "Night light",
    "Звук": "Sound",
    "Плач": "Crying",
    "Движение": "Motion",
    "Слежение": "Tracking",
    "Колыбельная": "Lullaby",
    "Мелодия": "Melody",
    "Режим воспроизведения": "Playback mode",
    "Громкость": "Volume",
    "Ночное видение": "Night vision",
    "Индикатор камеры": "Camera indicator",
    "Время на видео": "Video timestamp",
    "Обнаружение и оповещения": "Detection and alerts",
    "Реакция на плач": "Cry detection",
    "Реакция на звук": "Sound detection",
    "Чувствительность к звуку": "Sound sensitivity",
    "Реакция на движение": "Motion detection",
    "Чувствительность к движению": "Motion sensitivity",
    "Фильтр по людям": "People only",
    "Автослежение": "Auto tracking",
    "Диагностика": "Diagnostics",
    "Доступ по ONVIF": "ONVIF access",
    "Карта памяти": "Memory card",
    "Заряд": "Battery",
    "Заряд · подключено внешнее питание": "Battery · plugged in",
    "Питание и диагностика": "Power and diagnostics",
    "Заряд батареи": "Battery",
    "Внешнее питание": "External power",
    "Порог разряда": "Low battery threshold"
  };
  const englishLayout = JSON.parse(JSON.stringify(layout, (key, value) =>
    typeof value === "string" && Object.hasOwn(captions, value) ? captions[value] : value));

  const modes = [
    ["Рапунцель","Rapunzel"], ["Спокойных Снов","Sweet dreams"], ["Белый шум","White noise"],
    ["По кругу","Repeat all"], ["Повтор одной","Repeat one"], ["Вперемешку","Shuffle"],
    ["Низкая","Low"], ["Высокая","High"], ["Постоянный свет","Steady"],
    ["Дыхание","Breathing"], ["Перелив","Color cycle"]
  ];
  const modeName = (value, en) => modes.find(row => row.includes(value))?.[en ? 1 : 0] ?? value;
  function recipientName(value, en) {
    const fixed = [["Выключено","Off"], ["Только дома","Home only"], ["Все","All"]];
    const known = fixed.find(row => row.includes(value));
    if (known) return known[en ? 1 : 0];
    if (en && value.startsWith("Только ")) return "Only " + value.slice(7);
    if (!en && value.startsWith("Only ")) return "Только " + value.slice(5);
    return value;
  }

  // Native HA controls show raw options for dynamic recipient names and for
  // Tuya profiles installed in a different language. Keep every service value intact.
  class LocalChoice extends HTMLElement {
    constructor() {
      super();
      this.attachShadow({mode:"open"}).innerHTML = `
        <style>
          :host{display:block;min-width:0}
          label{display:flex;align-items:center;gap:12px;min-height:54px;font-size:14px}
          ha-card label{padding:0 12px;font-weight:500;min-height:58px}
          ha-icon{color:var(--state-icon-color,var(--primary-color));padding:0 6px}
          select{flex:1;min-width:40%;max-width:56%;margin-left:auto;padding:10px 8px;
            color:var(--primary-text-color);background:var(--secondary-background-color);
            font:inherit;font-weight:400;border:0;border-radius:10px;text-overflow:ellipsis}
          select:disabled{opacity:.55}
          small{color:var(--error-color)}
        </style>
        <label><ha-icon></ha-icon><span></span><select></select></label><small role="alert"></small>`;
      this.select = this.shadowRoot.querySelector("select");
      this.error = this.shadowRoot.querySelector("small");
      this.select.onchange = () => this.change();
    }
    setConfig(cfg) {
      this.cfg = cfg;
      this.shadowRoot.querySelector("ha-icon").setAttribute("icon",cfg.icon);
      this.shadowRoot.querySelector("span").textContent = cfg.name;
      if (cfg.standalone && !this.shadowRoot.querySelector("ha-card")) {
        const card = document.createElement("ha-card");
        card.append(this.shadowRoot.querySelector("label"));
        this.shadowRoot.append(card);
      }
      this.last = null;
      this.paint();
    }
    set hass(ha) { this.ha = ha; this.paint(); }
    paint() {
      if (!this.cfg || !this.ha) return;
      const state = this.ha.states[this.cfg.entity];
      const en = english(this.ha);
      if (state === this.last && en === this.en && this.pending === this.wasPending) return;
      this.last = state;
      this.en = en;
      this.wasPending = this.pending;
      const options = state?.attributes?.[this.cfg.effect ? "effect_list" : "options"] || [];
      const value = this.cfg.effect ? state?.attributes?.effect : state?.state;
      const available = !!state && !["unknown","unavailable"].includes(state.state) && options.length;
      this.select.disabled = !available || !!this.pending;
      const nodes = [];
      if (!available || !options.includes(value)) {
        const placeholder = document.createElement("option");
        placeholder.disabled = placeholder.selected = true;
        placeholder.textContent = available ? (en ? "Choose…" : "Выбрать…") : (en ? "Unavailable" : "Недоступно");
        nodes.push(placeholder);
      }
      if (available) for (const raw of options) {
        const option = document.createElement("option");
        option.value = raw;
        option.selected = value === raw;
        option.textContent = this.cfg.alerts ? recipientName(raw, en) : modeName(raw, en);
        nodes.push(option);
      }
      this.select.replaceChildren(...nodes);
    }
    async change() {
      if (this.pending || this.select.disabled) return;
      const {entity, effect} = this.cfg;
      const raw = this.select.value;
      const options = this.ha.states[entity]?.attributes?.[effect ? "effect_list" : "options"];
      if (!raw || !options?.includes(raw)) return;
      this.pending = true;
      this.error.textContent = "";
      this.paint();
      try {
        if (effect) await this.ha.callService("light","turn_on",{entity_id:entity,effect:raw});
        else await this.ha.callService("select","select_option",{entity_id:entity,option:raw});
      } catch {
        this.error.textContent = this.en ? "Unable to apply selection" : "Не удалось изменить настройку";
      } finally {
        this.pending = false;
        this.paint();
      }
    }
  }
  customElements.define("ramili-choice", LocalChoice);

  // No serial numbers, network addresses or registry IDs reach this row.
  class VideoBinding extends HTMLElement {
    constructor() {
      super();
      this.attachShadow({mode:"open"}).innerHTML = `
        <style>
          :host{display:flex;align-items:center;gap:12px;min-height:48px;padding:4px 0}
          ha-icon{color:var(--state-icon-color,var(--primary-color));padding:0 6px}
          small{display:block;color:var(--secondary-text-color);line-height:1.4}
        </style>
        <ha-icon icon="mdi:video-switch-outline"></ha-icon>
        <div><span></span><small></small><small id="time"></small></div>`;
    }
    setConfig(cfg) {
      const {automatic, last_change, en, zone} = cfg;
      this.shadowRoot.querySelector("span").textContent = en ? "Video source" : "Источник видео";
      this.shadowRoot.querySelector("small").textContent = automatic
        ? (en ? "Automatic by serial number" : "Автовыбор по серийному номеру")
        : (en ? "Selected camera" : "Выбранная камера");
      const stamp = this.shadowRoot.querySelector("#time");
      stamp.textContent = "";
      if (!automatic || !Number.isFinite(last_change) || last_change <= 0) return;
      const date = new Date(last_change * 1000);
      if (!Number.isFinite(date.getTime())) return;
      const options = {day:"numeric", month:"short", hour:"2-digit", minute:"2-digit", timeZone:zone};
      stamp.textContent = (en ? "Last switch · " : "Последняя смена · ") +
        date.toLocaleString(en ? "en-GB" : "ru-RU", options);
    }
  }
  customElements.define("ramili-video-binding", VideoBinding);

  function localizeModes(cards, ids, en) {
    // Replace rows only for a mixed-language installation. HA already translates
    // the built-in options for motion sensitivity, night vision and SD status.
    if (!!ids.english_profile === en) return;
    for (const card of cards) {
      for (const row of card.entities || []) {
        if (row.entity && [ids.melody,ids.repeat,ids.sound_sensitivity].includes(row.entity))
          row.type = "custom:ramili-choice";
      }
      const tile = card.type === "conditional" ? card.card : card;
      if (ids.nightlight && tile?.entity === ids.nightlight && tile.features?.some(f => f.type === "light-effect")) {
        tile.features = tile.features.filter(f => f.type !== "light-effect");
        const effect = {type:"custom:ramili-choice",entity:ids.nightlight, standalone:true, effect:true,
          icon:"mdi:creation",name:en ? "Light effect" : "Эффект ночника"};
        if (tile === card) cards.push(effect);
        else card.card = {type:"vertical-stack",cards:[tile,effect]};
      }
    }
  }
  const ptzField = {RV100:"ptz_script", RV100_2:"ptz_script_2"};

  // Lovelace may load the optional PTZ resource after the first dashboard render.
  const ptzTags = ["ramili-ptz-controls", "ramili-ptz-overlay"];
  const waitingForPtz = new Set();
  Promise.all(ptzTags.map(tag => customElements.whenDefined(tag))).then(() => {
    for (const panel of [...waitingForPtz]) panel.load();
  });

  function videoOverlay(name) {
    // Keep the caption above the sensor badges. Escape text before URI encoding.
    const text = Array.from(name);
    const short = text.length > 29 ? text.slice(0, 28).join("") + "…" : name;
    const safe = short.replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;");
    return "data:image/svg+xml;charset=UTF-8," + encodeURIComponent(
      '<svg xmlns="http://www.w3.org/2000/svg" width="384" height="216" viewBox="0 0 384 216">' +
      '<defs><linearGradient id="f" x1="0" y1="0" x2="0" y2="1">' +
      '<stop stop-color="#081320" stop-opacity="0"/><stop offset="1" stop-color="#05121D" stop-opacity=".85"/>' +
      '</linearGradient></defs><rect y="139" width="384" height="77" fill="url(#f)"/>' +
      '<text x="14" y="176" font-size="17" font-family="Roboto,Arial,sans-serif" font-weight="600" fill="white">' +
      safe + '</text></svg>');
  }

  function expand(value, ids) {
    if (typeof value === "string" && /^\$[a-z_]+$/.test(value)) {
      return ids[value.slice(1)] || null;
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

  function presetCard(ids, tokens, en) {
    // Keep the state condition on the card after loading the saved positions,
    // so enabling privacy later also removes the controls.
    return {
      type:"conditional", conditions:[
        {condition:"state",entity:ids.privacy,state:"off"},
        {condition:"state",entity:ids.camera,state_not:["unknown","unavailable"]}
      ],
      card:{type:"grid", square:false, columns:3, cards:tokens.map((preset, i) => ({
        type:"button", name:(en ? "Position " : "Позиция ") + (i + 1), show_icon:false,
        hold_action:{action:"none"}, double_tap_action:{action:"none"},
        tap_action:{
          action:"perform-action", perform_action:"onvif.ptz",
          target:{entity_id:ids.camera}, data:{move_mode:"GotoPreset", preset},
          confirmation:{text:(en ? "Move " + ids.label + " to position " : "Повернуть " + ids.label + " в позицию ") + (i + 1) + " (" + preset + ")?"}
        }
      }))}
    };
  }

  function inEditor(card) {
    for (let n=card; n; n=n.getRootNode()?.host) {
      if (n.preview === true || n.editMode === true || /(?:dialog-edit-card|card-preview|element-editor)/.test(n.localName)) return true;
    }
    return false;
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
    inEditor() { return inEditor(this); }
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

  // Both standalone and embedded controls share the same authorization boundary.
  // Never reuse a response after a reconnect, account switch or camera change.
  class AdminCard extends HTMLElement {
    constructor() {
      super();
      this.attachShadow({mode:"open"});
      this.$ = query => this.shadowRoot.querySelector(query);
      this.generation = 0;
      this.refresh = () => this.reset();
      this.offline = () => this.reset(true);
    }

    getCardSize() { return 1; }
    getGridOptions() { return {columns:"full", rows:"auto"}; }
    setConfig({model, camera, inline, settings_only}) {
      if ((this.needsCamera || model !== undefined || camera !== undefined) &&
          !(isSlot(model) && cameraId(camera))) throw Error("Ramili · model, camera");
      if (this.cfg && model === this.cfg.model && camera === this.cfg.camera &&
          inline === this.cfg.inline && settings_only === this.cfg.settings_only) return;
      this.cfg = {model, camera, inline, settings_only};
      this.reset();
    }

    set hass(ha) {
      const changed = this.ha?.connection !== ha?.connection || this.ha?.user?.id !== ha?.user?.id ||
        this.ha?.user?.is_admin !== ha?.user?.is_admin || english(this.ha) !== english(ha);
      this.ha = ha;
      if (changed) this.watch();
    }
    connectedCallback() {
      document.addEventListener("visibilitychange", this.refresh);
      this.watch();
    }
    disconnectedCallback() {
      document.removeEventListener("visibilitychange", this.refresh);
      this.watch(true);
    }
    watch(stop = false) {
      this.conn?.removeEventListener("ready", this.refresh);
      this.conn?.removeEventListener("disconnected", this.offline);
      this.conn = !stop && this.isConnected && this.ha?.user?.is_admin === true ? this.ha.connection : null;
      this.conn?.addEventListener("ready", this.refresh);
      this.conn?.addEventListener("disconnected", this.offline);
      this.reset(stop);
    }
    reset(stop = false) {
      ++this.generation;
      this.pending = false;
      this.hidden = this.ha?.user?.is_admin !== true;
      this.stopped = stop;
      this.renderReset();
    }
    ready() {
      return !!(this.cfg && this.conn && this.isConnected && this.ha?.user?.id &&
        this.ha.user.is_admin === true && !this.stopped && !document.hidden &&
        this.conn.connected !== false && this.ha.connected !== false && !inEditor(this));
    }
  }

  const levelChanged = "ramili-talk-minimum-changed";
  const validLevel = n => Number.isInteger(n) && n >= 0 && n <= 10;

  class TalkVolume extends AdminCard {
    constructor() {
      super();
      this.needsCamera = true;
      this.shadowRoot.innerHTML = `
        <style>
          :host{display:block;min-width:0;container-type:inline-size}
          :host([hidden]),[hidden]{display:none!important}
          ha-card{display:flex;align-items:center;gap:10px;padding:8px 12px;color:var(--primary-text-color)}
          ha-icon{display:grid;place-items:center;flex:none;width:36px;height:36px;border-radius:50%;
            color:var(--primary-color);background:color-mix(in srgb,var(--primary-color) 12%,transparent);
            --mdc-icon-size:20px}
          label{flex:1;min-width:0;overflow-wrap:anywhere;font-size:14px;font-weight:500;line-height:20px}
          small{display:block;color:var(--secondary-text-color);font-size:12px;font-weight:400;line-height:16px}
          button,select{box-sizing:border-box;min-height:42px;border-radius:10px;padding:0 10px;cursor:pointer;
            border:0;background:var(--secondary-background-color);font:inherit;color:inherit}
          select{width:72px;font-size:16px;text-align:center}
          button{color:var(--primary-color);font-size:14px}
          @container (max-width:300px){ha-icon{display:none}ha-card{gap:6px;padding:8px}}
        </style>
        <ha-card>
          <ha-icon icon="mdi:radio-handheld"></ha-icon>
          <label for="level"><span></span><small role="status"></small></label>
          <select id="level" disabled></select><button type="button" hidden></button>
        </ha-card>`;
      this.select = this.$("select");
      for (let i=0; i<=10; ++i) {
        const option = document.createElement("option");
        option.value = option.textContent = String(i);
        this.select.append(option);
      }
      this.select.onchange = () => this.request(Number(this.select.value));
      this.$("button").onclick = () => this.request();
      this.sync = event => {
        if (event.detail !== this && event.detail?.cfg?.camera === this.cfg?.camera) this.request();
      };
    }

    connectedCallback() {
      window.addEventListener(levelChanged, this.sync);
      super.connectedCallback();
    }
    disconnectedCallback() {
      window.removeEventListener(levelChanged, this.sync);
      super.disconnectedCallback();
    }
    renderReset() {
      clearTimeout(this.poll);
      this.level = this.revision = this.name = null;
      if (this.ready()) this.request();
      else this.paint();
    }

    paint(note="") {
      const en = english(this.ha);
      const title = en ? "Talkback volume" : "Громкость рации";
      const ready = this.ready(), loaded = validLevel(this.level);
      const camera = this.cfg?.model && label(this.cfg.model, this.name);
      this.$("span").textContent = this.cfg?.inline || !camera ? title : title + " · " + camera;
      this.$("small").textContent = note || (
        !loaded ? (!ready ? (en ? "Unavailable" : "Недоступно") :
          this.pending ? (en ? "Checking…" : "Проверка…") :
          (en ? "Check access and connection" : "Проверьте связь и доступ")) :
        this.level === 0 ? (en ? "Leave volume unchanged" : "Не менять громкость") :
          (en ? "Minimum during talkback" : "Минимум при разговоре"));
      this.select.disabled = this.pending || !loaded || !ready;
      this.select.value = loaded ? String(this.level) : "";
      this.select.hidden = !loaded;
      this.$("button").hidden = !ready || this.pending || loaded;
      this.$("button").textContent = en ? "Retry" : "Повторить";
    }

    async request(level, note) {
      const write = level !== undefined;
      if (!this.ready() || this.pending || (write && (!validLevel(level) ||
          !validLevel(this.level) || level === this.level))) return;
      clearTimeout(this.poll);
      const generation = this.generation;
      const {model, camera} = this.cfg;
      const en = english(this.ha);
      this.pending = true;
      const message = {type:"ramili_talk/talk_volume", model, camera};
      if (write) {
        Object.assign(message, {level, expected:this.level, revision:this.revision});
        this.paint(en ? "Saving…" : "Сохранение…");
      } else this.paint();
      try {
        const result = await this.ha.callWS(message);
        if (generation !== this.generation) return;
        if (!validLevel(result?.level) || (write && result.level !== level) ||
            typeof result.revision !== "string" || result.revision.length !== 16) throw Error();
        this.level = result.level;
        this.revision = result.revision;
        this.name = result.name;
        if (write) window.dispatchEvent(new CustomEvent(levelChanged, {detail:this}));
      } catch (error) {
        if (generation !== this.generation) return;
        this.level = this.revision = null;
        this.pending = false;
        if (write && error?.code === "changed") {
          return this.request(undefined, en ? "Changed elsewhere" : "Изменено в другом окне");
        }
        this.paint(error?.code === "busy" ? (en ? "Camera busy" : "Камера занята") : "");
        return;
      }
      this.pending = false;
      this.paint(note);
      // Other clients can edit this setting while this dashboard stays open.
      this.poll = setTimeout(() => this.request(), 60000);
    }
  }
  customElements.define("ramili-talk-volume", TalkVolume);

  class EventLog extends AdminCard {
    constructor() {
      super();
      this.shadowRoot.innerHTML = `
        <style>
          :host{display:block;min-width:0}
          :host([hidden]),[hidden]{display:none!important}
          button{display:flex;align-items:center;justify-content:center;min-height:44px;min-width:44px;
            padding:0 12px;border:0;border-radius:14px;font:inherit;cursor:pointer;
            color:var(--primary-text-color);background:none;touch-action:manipulation}
          button:disabled{opacity:.55;cursor:default}
          button:hover{background:var(--secondary-background-color)}
          ha-icon{color:var(--primary-color);--mdc-icon-size:22px}
          .actions{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,205px),1fr))}
          .actions button{min-height:54px;font-size:14px;font-weight:500;gap:10px}
          #problem{margin:0;padding:0 12px 12px}
          dialog{box-sizing:border-box;width:min(460px,94vw);max-width:94vw;max-height:80dvh;
            border:0;border-radius:18px;padding:0;color:var(--primary-text-color);
            background:var(--card-background-color,#fff);box-shadow:0 12px 40px #0003}
          dialog[open]{display:flex;flex-direction:column}
          dialog::backdrop{background:#0007}
          header{display:flex;align-items:center;padding:8px 6px 8px 18px;border-bottom:1px solid var(--divider-color)}
          h2{flex:1;margin:0;font-size:17px;font-weight:500}
          ul{overflow:auto;overscroll-behavior:contain;list-style:none;padding:0 18px;margin:0}
          li{display:flex;flex-direction:column;gap:2px;padding:10px 0;font-size:14px;overflow-wrap:anywhere}
          li+li{border-top:1px solid var(--divider-color)}
          small,p{font-size:13px;color:var(--secondary-text-color);font-variant-numeric:tabular-nums}
          p{margin:18px}
        </style>
        <ha-card>
          <div class="actions">
            <button type="button" id="settings" aria-haspopup="dialog">
              <ha-icon icon="mdi:cog-outline"></ha-icon><bdi></bdi>
            </button>
            <button type="button" id="open" aria-haspopup="dialog">
              <ha-icon icon="mdi:history"></ha-icon><span></span>
            </button>
          </div>
          <div id="problem" role="status" hidden></div>
        </ha-card>
        <dialog aria-labelledby="heading">
          <header>
            <h2 id="heading"></h2>
            <button type="button" id="refresh"><ha-icon icon="mdi:refresh"></ha-icon></button>
            <button type="button" id="close" autofocus><ha-icon icon="mdi:close"></ha-icon></button>
          </header>
          <p role="status"></p><ul></ul>
        </dialog>`;
      this.dialog = this.$("dialog");
      this.$("#settings").onclick = async () => {
        if (!this.ready() || this.dialog.open) return;
        const id = this.generation;
        const button = this.$("#settings");
        button.disabled = true;
        this.$("#problem").hidden = true;
        try {
          const editor = await import("/ramili_talk/settings.js" + new URL(import.meta.url).search);
          if (id === this.generation && this.ready()) await editor.openSettings(this.ha);
        } catch {
          this.$("#problem").textContent = english(this.ha)
            ? "Could not load settings. Refresh Home Assistant."
            : "Настройки не загрузились. Обновите страницу Home Assistant.";
          this.$("#problem").hidden = false;
        } finally {
          button.disabled = !this.ready();
        }
      };
      this.$("#open").onclick = () => {
        if (this.cfg?.settings_only || !this.ready() || this.dialog.open) return;
        this.dialog.showModal();
        this.request();
      };
      this.$("#close").onclick = () => {
        this.clear();
        this.dialog.close();
      };
      this.dialog.onclose = () => { if (!this.dialog.open) this.clear(); };
      this.$("#refresh").onclick = () => this.request();
    }
    clear() {
      ++this.generation;
      this.pending = false;
      this.$("ul").replaceChildren();
      this.$("p").textContent = "";
    }
    renderReset() {
      if (this.dialog.open) this.dialog.close();
      this.clear();
      const en = english(this.ha);
      this.$("span").textContent = this.$("h2").textContent = en ? "Event log" : "Журнал событий";
      this.$("bdi").textContent = en ? "Ramili settings" : "Настройки Ramili";
      this.$("#open").hidden = !!this.cfg?.settings_only;
      this.$("#open").disabled = this.$("#settings").disabled = !this.ready();
      for (const [id, name] of [["#close", en ? "Close" : "Закрыть"], ["#refresh", en ? "Refresh" : "Обновить"]]) {
        this.$(id).title = name;
        this.$(id).setAttribute("aria-label", name);
      }
    }

    async request() {
      if (this.cfg?.settings_only || !this.ready() || !this.dialog.open || this.pending) return;
      const generation = ++this.generation;
      const en = english(this.ha);
      this.pending = this.$("#refresh").disabled = true;
      const status = this.$("p");
      status.hidden = false;
      status.textContent = en ? "Loading…" : "Загрузка…";
      this.$("ul").replaceChildren();
      try {
        const {events} = await this.ha.callWS({type:"ramili_talk/event_log",language:en ? "en" : "ru"});
        if (generation !== this.generation || !this.dialog.open) return;
        if (!Array.isArray(events)) throw Error();
        const rows = events.filter(row => isSlot(row?.model) && cameraId(row.camera) &&
          typeof row.label === "string" && typeof row.time === "string" &&
          (!this.cfg.model || (row.model === this.cfg.model && row.camera === this.cfg.camera))
        ).slice(0, 50);
        for (const row of rows) {
          const item = document.createElement("li");
          const info = document.createElement("small");
          info.textContent = row.time + " · " + label(row.model, row.name, en);
          const text = document.createElement("span");
          text.textContent = row.label;
          item.append(info, text);
          this.$("ul").append(item);
        }
        status.hidden = rows.length > 0;
        status.textContent = en ? "No events yet" : "Событий пока нет";
      } catch {
        if (generation !== this.generation) return;
        status.textContent = en ? "Unable to load events" : "Не удалось загрузить события";
      }
      this.pending = this.$("#refresh").disabled = false;
    }
  }
  customElements.define("ramili-event-log", EventLog);

  function addAudioControls(cards, ids, graphs, en, admin) {
    const speaker = cards.findIndex(c => c.type === "tile" && c.entity === ids.volume);
    if (admin && speaker >= 0 && ids.volume) {
      cards.splice(speaker + 1, 0, {
        type:"custom:ramili-talk-volume", model:ids.slot, camera:ids.camera, inline:true
      });
    }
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

  const editorFields = en => [
    {name:"view", required:true, selector:{select:{mode:"dropdown",options:[
      {value:"monitor",label:en ? "Monitor" : "Монитор"}, {value:"settings",label:en ? "Settings" : "Настройки"}
    ]}}},
    {name:"live", selector:{boolean:{}}},
    {name:"climate_graphs", selector:{boolean:{}}},
    ...Object.values(ptzField).map(name => ({name, selector:{entity:{filter:[{domain:"script"}]}}}))
  ];
  const englishLabels = {
    view:"View", model:"Camera", live:"Show live video", climate_graphs:"Temperature and humidity graphs",
    ptz_script:"RV100 PTZ script", ptz_script_2:"RV100 #2 PTZ script"
  };
  const labels = {
    view:"Вид", model:"Камера", live:"Показывать живое видео", climate_graphs:"Графики температуры и влажности",
    ptz_script:"Сценарий поворота RV100", ptz_script_2:"Сценарий поворота RV100 №2"
  };
  class RamiliPanelEditor extends HTMLElement {
    constructor() {
      super();
      this.form = document.createElement("ha-form");
      this.choices = [];
      this.names = {};
      this.generation = 0;
      this.reload = () => this.fetchSlots();
      this.form.computeLabel = field => (english(this.ha) ? englishLabels : labels)[field.name];
      this.form.computeHelper = field => {
        if (field.name === "climate_graphs") return english(this.ha)
          ? "Last 24 hours. Choose sensors under Cameras and timers."
          : "За 24 часа. Датчики можно выбрать в разделе «Камеры и таймеры».";
        return field.name.startsWith("ptz_script")
          ? (english(this.ha) ? "Clear this field to use built-in pan and tilt controls."
            : "Очистите поле, чтобы перейти на встроенное управление поворотом.") : "";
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
      const languageChanged = english(this.ha) !== english(value);
      this.ha = this.form.hass = value;
      if (languageChanged && !changed && this.config) this.setConfig(this.config);
      if (changed) {
        this.choices = [];
        this.names = {};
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
        this.names = Object.fromEntries(this.choices.map(slot => [slot, mapping[slot].name]));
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
      const en = english(this.ha);
      const fields = editorFields(en).filter(({name}) => {
        if (name === "view") return true;
        if (this.data.view === "settings") return name === "climate_graphs";
        // Only existing cards with an explicit script need the legacy selector.
        return name === "live" || (config[name] &&
          (this.data.model === "all" || ptzField[this.data.model] === name));
      });
      const key = JSON.stringify([en, choices, this.names, fields.map(f => f.name)]);
      if (key !== this.schemaKey) {
        this.schemaKey = key;
        fields.splice(1,0,{name:"model",required:true,selector:{select:{mode:"dropdown",options:[
          {value:"all",label:en ? "All cameras" : "Все подключённые"}, ...choices.map(value => ({value,label:label(value,this.names[value],en)}))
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
      this.offline = () => this.clear(english(this.ha) ? "Home Assistant is unavailable." : "Home Assistant недоступен.");
    }

    setConfig(config) {
      const view = config.view || "monitor";
      if (!["monitor", "settings"].includes(view) ||
          (config.model && !isSlot(config.model))) {
        throw Error(appEnglish() ? "Select monitor or settings and a valid RV100 or VRC400 camera." : "Выберите monitor или settings и модель RV100 или VRC400.");
      }
      for (const [key, domain] of [["ptz_script","script"],["ptz_script_2","script"],["notifications","input_select"]]) {
        if (config[key] && !new RegExp("^"+domain+"[.][a-z0-9_]+$").test(config[key])) {
          throw Error((appEnglish() ? "Check the field " : "Проверьте поле ") + key);
        }
      }
      this.config = {...config,view};
      this.load();
    }

    set hass(value) {
      const changed = this.ha?.connection !== value?.connection ||
        this.ha?.user?.id !== value?.user?.id || this.ha?.user?.is_admin !== value?.user?.is_admin ||
        english(this.ha) !== english(value);
      this.ha = value;
      // The dialog lives outside the cards to survive an options reload.
      document.querySelector("ramili-settings")?.updateHass?.(value);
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
      if (!this.conn) return;
      // Reload the selected cameras when the config entry is reconfigured
      // while this dashboard stays open. Do not retain old controls.
      let active = true;
      const subscription = this.conn.subscribeMessage?.(event => {
        if (!active || event?.item?.url?.split("?")[0] !== "/ramili_talk/panel.js") return;
        if (event.change_type === "removed") this.clear(english(this.ha) ? "Ramili Baby Monitor is unavailable." : "Интеграция «Видеоняни Ramili» недоступна.");
        if (event.change_type === "added") this.load();
      }, {type:"frontend/subscribe_extra_js"}).catch(() => undefined);
      // The event carries no camera data. Request the current user's mapping
      // again, including when a previously absent camera comes back online.
      const video = this.conn.subscribeMessage?.(() => {
        if (active && this.conn?.connected !== false) this.load(true);
      }, {type:"ramili_talk/subscribe_video"}).catch(() => undefined);
      this.unsubscribe = () => {
        active = false;
        for (const sub of [subscription, video]) sub?.then(stop => stop?.()).catch(() => {});
      };
    }

    clear(message) {
      waitingForPtz.delete(this);
      ++this.generation;
      this.childrenHA = [];
      this.pending = [];
      this.rows = new Map();
      this.grid = this.waiting = null;
      this.shadowRoot.replaceChildren();
      if (!message) return;
      const p = document.createElement("p");
      p.textContent = message + " ";
      const btn = document.createElement("button");
      btn.textContent = english(this.ha) ? "Retry" : "Обновить";
      btn.onclick = this.retry;
      p.append(btn);
      this.shadowRoot.append(p);
    }

    async load(sourceChanged = false) {
      if (!sourceChanged || !this.grid) this.clear();
      else ++this.generation;
      if (!this.isConnected || !this.ha || !this.config) return;
      const id = this.generation;
      try {
        const [mapping, helpers] = await Promise.all([
          this.ha.callWS({type:"ramili_talk/panel"}), window.loadCardHelpers()
        ]);
        if (id !== this.generation) return;
        const cfg = this.config;
        const en = english(this.ha);
        const template = en ? englishLayout : layout;
        const available = slots(mapping);
        const chosen = available.filter(m => !cfg.model || m === cfg.model);
        const multiplePads = available.filter(m => m.startsWith("RV100")).length > 1;
        const adminSettings = cfg.view === "settings" && this.ha.user?.is_admin === true;
        const unavailable = en ? "Choose an available camera in Ramili Baby Monitor settings." :
          "Выберите доступную камеру в настройках «Видеоняни Ramili».";
        if (!chosen.length && !adminSettings) return this.clear(unavailable);
        const style = document.createElement("style");
        style.textContent = ":host{display:block;min-width:0}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,324px),1fr));gap:12px;align-items:start}.grid>*{min-width:0}.wide{grid-column:1/-1}";
        const grid = this.grid || document.createElement("div");
        grid.className = "grid";
        this.waiting?.remove();
        this.waiting = null;
        if (!chosen.some(m => mapping[m].video_disabled === true || this.ha.states[mapping[m].camera])) {
          const waiting = this.waiting = document.createElement("p");
          waiting.textContent = !chosen.length ? unavailable :
            en ? "Waiting for camera data from Home Assistant…" : "Ожидаем данные камер от Home Assistant…";
          grid.append(waiting);
        }
        // Keep unchanged stacks in place. Moving even an identical camera
        // element to a new parent tears down its player and talk controls.
        const rows = new Map();
        this.childrenHA = [];
        this.pending = [];
        const append = (spec,wide=false,entity) => {
          if (!spec || (spec.type === "vertical-stack" && !spec.cards.length)) return;
          const key = JSON.stringify([entity, wide, spec]);
          const previous = this.rows.get(key);
          if (previous?.card) {
            rows.set(key, previous);
            this.childrenHA.push(previous.card);
            return;
          }
          // Registry IDs can arrive before the first state update. Reserve the
          // position so a late camera or selector never restarts an active feed.
          const row = {};
          rows.set(key, row);
          const mount = () => {
            const card = row.card = helpers.createCardElement(spec);
            if (wide) card.classList.add("wide");
            else this.waiting?.remove();
            card.hass = this.ha;
            this.childrenHA.push(card);
            row.node?.replaceWith(card);
            row.node = card;
          };
          if (entity && !this.ha.states[entity]) {
            row.node = document.createComment("ramili");
            this.pending.push({entity, mount});
          } else mount();
        };
        if (cfg.view === "monitor") {
          append(template.heading,true);
          // A configured Ramili mode takes precedence over the optional legacy helper.
          const alerts = mapping.notifications || cfg.notifications;
          if (alerts) {
            const spec = expand(template.selector, {alerts});
            if (mapping.notifications && en !== (mapping.recipient_language === "en")) {
              append({type:"custom:ramili-choice",alerts:true,standalone:true,entity:alerts,
                icon:spec.icon,name:spec.name},true,alerts);
            } else append(spec,true,alerts);
          }
        }
        for (const part of cfg.view === "monitor" ? ["monitor"] : ["audio","detection"]) {
          for (const slot of chosen) {
            const model = slot.split("_")[0];
            const name = label(slot, mapping[slot].name, en);
            if (mapping[slot].video_disabled === true) {
              if (part !== "detection") append({type:"custom:ramili-video-disabled",model:slot,name});
              continue;
            }
            const {video_binding, ...entities} = mapping[slot];
            const ids = {...entities, slot, label:name,
              subtitle:name, nightlight_name:(en ? "Night light · " : "Ночник · ") + name,
              english_profile:mapping.english_profiles?.includes(slot)};
            if (part === "monitor") ids.overlay = videoOverlay(name);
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
            const cards = expand(template[model][part],ids);
            if (part === "detection" && typeof video_binding?.automatic === "boolean") {
              const {automatic,last_change} = video_binding;
              const row = {type:"custom:ramili-video-binding",automatic,last_change,en,
                zone:this.ha.config?.time_zone};
              const last = cards.at(-1);
              if (last?.type === "entities") last.entities.push(row);
              else cards.push({type:"entities",entities:[row]});
            }
            if (part === "monitor" && en) {
              for (const card of cards.filter(c => c.type === "glance")) {
                for (const row of card.entities) if (row.entity === ids.nightlight) row.name = "Light";
              }
            }
            localizeModes(cards, ids, en);
            if (part === "audio") addAudioControls(cards, ids,
              cfg.climate_graphs === true && (mapping.climate_graphs?.[slot] || {}),
              english(this.ha), this.ha.user?.is_admin === true);
            if (mismatch) cards.push({type:"markdown",
              content:(en ? "Check the PTZ script and stop button for " : "Проверьте сценарий поворота и кнопку остановки для ") +
                (/^[\p{L}\p{Nd} №-]+$/u.test(name) ? name : label(slot, null, en)) + "."});
            const tokens = mapping.presets?.[slot];
            if (part === "monitor" && model === "RV100" && ids.privacy &&
                Array.isArray(tokens) && tokens.length) cards.push(presetCard(ids, tokens, en));
            if (cfg.live === false) {
              for (const card of cards) if (card.type === "picture-elements") card.camera_view = "auto";
            }
            // Reuse the same guard as an existing Ramili tile on a user dashboard.
            // Keep the talk buttons, timers and the other camera mounted.
            if (part === "monitor") {
              const index = cards.findIndex(card => card.type === "picture-elements");
              if (index >= 0) cards[index] = {type:"custom:ramili-video-source",model:slot,card:cards[index]};
            }
            append({type:"vertical-stack",cards},false,ids.camera);
          }
        }
        // Never turn a scoped event log into an all-camera query during repair.
        if (adminSettings) {
          const scope = cfg.model && chosen.length && (mapping[cfg.model].video_disabled === true ?
            {settings_only:true} : {model:cfg.model, camera:mapping[cfg.model].camera});
          append({type:"custom:ramili-event-log", ...scope}, true);
        }
        if (!this.grid) {
          grid.append(...[...rows.values()].map(row => row.node));
          this.shadowRoot.append(style, grid);
          this.grid = grid;
        } else {
          for (const [key, row] of this.rows) if (rows.get(key) !== row) row.node.remove();
          // Slot order is stable. Insert only the new/replaced rows, in front
          // of their next sibling, so healthy feeds stay connected throughout.
          let next = null;
          for (const [key, row] of [...rows].reverse()) {
            if (this.rows.get(key) !== row) grid.insertBefore(row.node, next);
            next = row.node;
          }
        }
        this.rows = rows;
      } catch {
        if (this.generation === id) this.clear(english(this.ha) ? "Check your Ramili Baby Monitor connection and permissions." : "Проверьте подключение «Видеоняни Ramili» и права доступа.");
      }
    }
  }

  customElements.define(TAG,RamiliPanel);
  window.customCards = window.customCards || [];
  window.customCards.push({type:TAG, name:appEnglish() ? "Ramili · Baby monitors" : "Ramili · Видеоняни",
    description:appEnglish() ? "Video, talkback and settings for RV100 and VRC400 cameras." : "Видео, рация и настройки камер RV100 и VRC400.", preview:false});
})();
