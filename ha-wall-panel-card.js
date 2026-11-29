const CARD_TAG = "ha-wall-panel-card";
const EDITOR_TAG = "ha-wall-panel-card-editor";

const TAB_META = {
  home: { label: "Maison", icon: "home" },
  climate: { label: "Clim", icon: "climate" },
  lights: { label: "Lumières", icon: "lights" },
  access: { label: "Accès", icon: "access" },
  openings: { label: "Ouvertures", icon: "openings" },
  pool: { label: "Pool", icon: "pool" },
  sound: { label: "Son", icon: "sound" },
  tv: { label: "TV", icon: "tv" },
  info: { label: "Infos", icon: "info" },
};

const DEFAULT_TAB_ORDER = ["home", "climate", "lights", "access", "openings", "pool", "sound", "tv", "info"];

const DEFAULT_CONFIG = {
  title: "Maison",
  subtitle: "",
  greeting: "Bienvenue",
  tab_order: DEFAULT_TAB_ORDER,
  climate: { entities: [] },
  lights: { entities: [] },
  access: { entities: [] },
  openings: { entities: [] },
  pool: { temperature: "", ph: "", lights: [] },
  sound: { zones: [] },
  tv: { zones: [] },
  info: { items: [] },
};

function deepClone(value) {
  return JSON.parse(JSON.stringify(value));
}

function normalizeArray(value) {
  return Array.isArray(value) ? value.filter(Boolean) : [];
}

function normalizeEntry(entry) {
  if (!entry) return null;
  if (typeof entry === "string") {
    return { entity: entry, name: "", group: "", type: "" };
  }
  if (typeof entry === "object" && entry.entity) {
    return {
      entity: entry.entity,
      name: entry.name || "",
      group: entry.group || "",
      type: String(entry.type || entry.kind || "").toLowerCase(),
    };
  }
  return null;
}

function normalizeItems(items) {
  return normalizeArray(items)
    .map((item) => {
      if (!item) return null;
      if (typeof item === "string") return { label: item, entity: "", value: "" };
      return {
        label: item.label || "",
        entity: item.entity || "",
        value: item.value || "",
      };
    })
    .filter(Boolean);
}

function normalizeConfig(input) {
  const config = deepClone({ ...DEFAULT_CONFIG, ...(input || {}) });
  config.tab_order = normalizeArray(config.tab_order).length ? normalizeArray(config.tab_order) : DEFAULT_TAB_ORDER;
  config.climate = { entities: normalizeArray(config.climate?.entities) };
  config.lights = {
    entities: normalizeArray(config.lights?.entities).map((entry) => normalizeEntry(entry)).filter(Boolean),
  };
  config.access = {
    entities: normalizeArray(config.access?.entities).map((entry) => normalizeEntry(entry)).filter(Boolean),
  };
  config.openings = {
    entities: normalizeArray(config.openings?.entities).map((entry) => normalizeEntry(entry)).filter(Boolean),
  };
  config.pool = {
    temperature: config.pool?.temperature || "",
    ph: config.pool?.ph || "",
    lights: normalizeArray(config.pool?.lights).map((entry) => normalizeEntry(entry)).filter(Boolean),
  };
  config.sound = {
    zones: normalizeArray(config.sound?.zones).map((entry) => normalizeEntry(entry)).filter(Boolean),
  };
  config.tv = {
    zones: normalizeArray(config.tv?.zones).map((entry) => normalizeEntry(entry)).filter(Boolean),
  };
  config.info = { items: normalizeItems(config.info?.items) };
  return config;
}

function friendlyState(hass, entityId) {
  return entityId ? hass.states[entityId] || null : null;
}

function nameFor(hass, entityId, fallback = "") {
  const stateObj = friendlyState(hass, entityId);
  return stateObj?.attributes?.friendly_name || fallback || entityId || "";
}

function formatNumber(value, digits = 0) {
  const num = Number(value);
  if (!Number.isFinite(num)) return "—";
  return digits > 0 ? num.toFixed(digits) : String(Math.round(num));
}

function formatTemp(stateObj) {
  if (!stateObj) return "—";
  const unit = stateObj.attributes.unit_of_measurement || "°C";
  return `${formatNumber(stateObj.state, unit === "°C" ? 1 : 0)}${unit}`;
}

function isOn(stateObj) {
  return !!stateObj && !["off", "unavailable", "unknown", "idle", "standby"].includes(stateObj.state);
}

function clamp(value, min, max) {
  return Math.min(max, Math.max(min, value));
}

function domainOf(entityId = "") {
  return String(entityId).split(".")[0] || "";
}

function isCover(entryOrState, stateObj) {
  const entityId = typeof entryOrState === "string" ? entryOrState : entryOrState?.entity || "";
  const currentState = stateObj || entryOrState;
  const type = typeof entryOrState === "object" ? String(entryOrState.type || "").toLowerCase() : "";
  return (
    type === "shutter" ||
    type === "volet" ||
    domainOf(entityId) === "cover" ||
    currentState?.attributes?.device_class === "shutter"
  );
}

function openingIsActive(entry, stateObj) {
  if (!stateObj) return false;
  if (isCover(entry, stateObj)) {
    return stateObj.state === "open" || stateObj.state === "opening";
  }
  return ["on", "open", "opening", "detected"].includes(stateObj.state);
}

function resolveOpeningKind(entry, stateObj) {
  const explicit = String(entry?.type || "").toLowerCase();
  if (["window", "fenetre", "fenêtre"].includes(explicit)) return "window";
  if (["door", "porte"].includes(explicit)) return "door";
  if (["baie", "bay", "sliding"].includes(explicit)) return "baie";
  if (["shutter", "volet"].includes(explicit)) return "shutter";

  const deviceClass = stateObj?.attributes?.device_class || "";
  if (deviceClass === "window") return "window";
  if (deviceClass === "door") return "door";
  if (deviceClass === "garage_door") return "baie";
  if (deviceClass === "shutter") return "shutter";

  const label = `${entry?.name || ""} ${stateObj?.attributes?.friendly_name || ""}`.toLowerCase();
  if (label.includes("volet")) return "shutter";
  if (label.includes("baie")) return "baie";
  if (label.includes("fenêtre") || label.includes("fenetre")) return "window";
  if (label.includes("porte")) return "door";
  return "opening";
}

function openingLabel(entry, stateObj) {
  if (!stateObj) return "Indisponible";
  const kind = resolveOpeningKind(entry, stateObj);
  if (isCover(entry, stateObj)) {
    if (stateObj.state === "opening") return "Ouverture…";
    if (stateObj.state === "closing") return "Fermeture…";
    return stateObj.state === "open" ? "Ouvert" : "Fermé";
  }
  if (kind === "window") return openingIsActive(entry, stateObj) ? "Fenêtre ouverte" : "Fenêtre fermée";
  if (kind === "door") return openingIsActive(entry, stateObj) ? "Porte ouverte" : "Porte fermée";
  if (kind === "baie") return openingIsActive(entry, stateObj) ? "Baie ouverte" : "Baie fermée";
  return openingIsActive(entry, stateObj) ? "Ouvert" : "Fermé";
}

function openingKindLabel(entry, stateObj) {
  const kind = resolveOpeningKind(entry, stateObj);
  if (kind === "window") return "Fenêtre";
  if (kind === "door") return "Porte";
  if (kind === "baie") return "Baie";
  if (kind === "shutter") return "Volet";
  return "Ouverture";
}

function escapeHtml(value) {
  return String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function iconSvg(kind) {
  const icons = {
    home: '<path d="M4 11.2 L12 4.4 L20 11.2 V20 H14.4 V14.2 H9.6 V20 H4 Z" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linejoin="round"/>',
    climate: '<path d="M12 3.6 V8.2" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/><circle cx="12" cy="14.4" r="4.4" fill="none" stroke="currentColor" stroke-width="1.4"/><path d="M12 8.2 V10" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/>',
    lights: '<path d="M12 3.6 a6 6 0 0 1 3.4 10.9 V16.6 H8.6 V14.5 A6 6 0 0 1 12 3.6 Z" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linejoin="round"/><path d="M9.4 19.2 H14.6" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/>',
    access: '<circle cx="9.2" cy="12" r="3.4" fill="none" stroke="currentColor" stroke-width="1.4"/><path d="M12.4 12 H20 V14.6 H17.4 V17" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/>',
    info: '<path d="M4.6 16.6 L7.2 9.2 H9.8 L7.2 16.6 Z M12.2 7.4 H19.4 M12.2 12 H19.4 M12.2 16.6 H17.2" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/>',
    pool: '<path d="M4 16.6 C6.2 14.8 8.4 14.8 10.6 16.6 C12.8 18.4 15 18.4 17.2 16.6 C18.2 15.8 19.2 15.6 20 15.8" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/><path d="M4 12.4 C6.2 10.6 8.4 10.6 10.6 12.4 C12.8 14.2 15 14.2 17.2 12.4 C18.2 11.6 19.2 11.4 20 11.6" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/><path d="M8.4 7.2 C9.2 5.6 10.6 5 12 5.8 C13.4 6.6 13.8 8.2 13 9.6" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/>',
    sound: '<path d="M4.6 9 H8.4 L13 4.8 V19.2 L8.4 15 H4.6 Z" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linejoin="round"/><path d="M15.4 9.2 C16.8 10.4 16.8 13.6 15.4 14.8" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/><path d="M17.4 7.2 C19.8 9.2 19.8 14.8 17.4 16.8" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/>',
    tv: '<rect x="3.5" y="5.5" width="17" height="11.5" rx="1.6" fill="none" stroke="currentColor" stroke-width="1.4"/><path d="M8.5 19.2 H15.5" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/><path d="M12 17 V19.2" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/>',
    openings: '<path d="M5 4.5 H19 V19.5 H5 Z" fill="none" stroke="currentColor" stroke-width="1.4"/><path d="M12 4.5 V19.5" fill="none" stroke="currentColor" stroke-width="1.4"/><path d="M12 12 L18.5 7.5" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/>',
  };
  return `<svg width="22" height="22" viewBox="0 0 24 24" aria-hidden="true">${icons[kind] || ""}</svg>`;
}

function speakerStatus(stateObj) {
  if (!stateObj) return "—";
  if (stateObj.attributes.is_volume_muted) return "Muet";
  if (stateObj.state === "playing") return "En lecture";
  if (stateObj.state === "paused") return "En pause";
  if (stateObj.state === "idle") return "Libre";
  return stateObj.state;
}

class HaWallPanelCard extends HTMLElement {
  static getConfigElement() {
    return document.createElement(EDITOR_TAG);
  }

  static getStubConfig() {
    return {
      title: "Maison",
      climate: { entities: [] },
      lights: { entities: [] },
      access: { entities: [] },
      openings: { entities: [] },
      pool: { temperature: "", ph: "", lights: [] },
      sound: { zones: [] },
      tv: { zones: [] },
      info: { items: [] },
    };
  }

  setConfig(config) {
    this._config = normalizeConfig(config);
    if (!this.shadowRoot) {
      this.attachShadow({ mode: "open" });
      this._activeTab = "home";
    }
    this.render();
  }

  set hass(hass) {
    this._hass = hass;
    this.render();
  }

  connectedCallback() {
    if (!this.shadowRoot) {
      this.attachShadow({ mode: "open" });
    }
    if (!this._activeTab) {
      this._activeTab = "home";
    }
    this.render();
  }

  getCardSize() {
    return 8;
  }

  get availableTabs() {
    if (!this._config || !this._hass) return ["home"];
    const config = this._config;
    const entries = {
      climate: config.climate.entities.length,
      lights: config.lights.entities.length,
      access: config.access.entities.length,
      openings: config.openings.entities.length,
      pool: Boolean(config.pool.temperature || config.pool.ph || config.pool.lights.length),
      sound: config.sound.zones.length,
      tv: config.tv.zones.length,
      info: config.info.items.length,
    };
    return config.tab_order.filter((tab) => tab === "home" || entries[tab]);
  }

  render() {
    if (!this.shadowRoot || !this._config) return;
    const tabs = this.availableTabs;
    if (!tabs.includes(this._activeTab)) {
      this._activeTab = tabs[0] || "home";
    }
    const body = this.renderTab(this._activeTab);
    this.shadowRoot.innerHTML = `
      <style>${this.styles()}</style>
      <ha-card>
        <div class="shell">
          <header class="brand">
            <p class="kicker">${escapeHtml(this._config.greeting || "Bienvenue")}</p>
            <h1 class="title">${escapeHtml(this._config.title || "Maison")}</h1>
            ${this._config.subtitle ? `<p class="subtitle">${escapeHtml(this._config.subtitle)}</p>` : ""}
          </header>
          <nav class="dock" aria-label="Navigation">
            ${tabs
              .map(
                (tab) => `
                  <button class="dock-item${this._activeTab === tab ? " on" : ""}" data-tab="${tab}">
                    ${iconSvg(TAB_META[tab]?.icon || "home")}
                    <span>${escapeHtml(TAB_META[tab]?.label || tab)}</span>
                  </button>
                `
              )
              .join("")}
          </nav>
          <main class="stage">${body}</main>
        </div>
      </ha-card>
    `;
    this.bind();
  }

  bind() {
    this.shadowRoot.querySelectorAll("[data-tab]").forEach((button) => {
      button.addEventListener("click", () => {
        this._activeTab = button.dataset.tab;
        this.render();
      });
    });

    this.shadowRoot.querySelectorAll("[data-action]").forEach((button) => {
      button.addEventListener("click", async () => {
        const { action, entity, extra = "" } = button.dataset;
        if (!this._hass || !entity) return;
        const [domain] = entity.split(".");
        if (action === "toggle") {
          await this._hass.callService("homeassistant", "toggle", { entity_id: entity });
          return;
        }
        if (action === "light-brightness") {
          const current = friendlyState(this._hass, entity);
          const currentPct = Number(current?.attributes?.brightness || 0) / 255;
          const delta = extra === "up" ? 25 : -25;
          const nextPct = clamp(Math.round(currentPct * 100) + delta, 1, 100);
          await this._hass.callService("light", "turn_on", {
            entity_id: entity,
            brightness_pct: nextPct,
          });
          return;
        }
        if (action === "climate-step") {
          const stateObj = friendlyState(this._hass, entity);
          const current = Number(stateObj?.attributes?.temperature);
          const target = clamp(current + Number(extra || 0), 10, 32);
          await this._hass.callService("climate", "set_temperature", {
            entity_id: entity,
            temperature: target,
          });
          return;
        }
        if (action === "lock-toggle") {
          const service = domain === "lock" && friendlyState(this._hass, entity)?.state === "locked" ? "unlock" : "lock";
          await this._hass.callService("lock", service, { entity_id: entity });
          return;
        }
        if (action === "cover-toggle") {
          const stateObj = friendlyState(this._hass, entity);
          const service = stateObj?.state === "open" ? "close_cover" : "open_cover";
          await this._hass.callService(domain, service, { entity_id: entity });
          return;
        }
        if (action === "media-toggle") {
          await this._hass.callService("media_player", "media_play_pause", { entity_id: entity });
          return;
        }
        if (action === "media-mute") {
          const stateObj = friendlyState(this._hass, entity);
          await this._hass.callService("media_player", "volume_mute", {
            entity_id: entity,
            is_volume_muted: !stateObj?.attributes?.is_volume_muted,
          });
          return;
        }
        if (action === "media-volume") {
          const stateObj = friendlyState(this._hass, entity);
          const current = Number(stateObj?.attributes?.volume_level || 0);
          const next = clamp(current + Number(extra || 0), 0, 1);
          await this._hass.callService("media_player", "volume_set", {
            entity_id: entity,
            volume_level: next,
          });
          return;
        }
        if (action === "media-power") {
          const stateObj = friendlyState(this._hass, entity);
          const service = isOn(stateObj) ? "turn_off" : "turn_on";
          await this._hass.callService("media_player", service, { entity_id: entity });
          return;
        }
      });
    });
  }

  renderTab(tab) {
    switch (tab) {
      case "climate":
        return this.renderClimate();
      case "lights":
        return this.renderLights();
      case "access":
        return this.renderAccess();
      case "openings":
        return this.renderOpenings();
      case "pool":
        return this.renderPool();
      case "sound":
        return this.renderSound();
      case "tv":
        return this.renderTv();
      case "info":
        return this.renderInfo();
      default:
        return this.renderHome();
    }
  }

  renderHome() {
    const cards = [];
    if (this._config.climate.entities.length) {
      cards.push(this.summaryCard("Climatisation", `${this._config.climate.entities.length} zones`));
    }
    if (this._config.lights.entities.length) {
      const active = this._config.lights.entities.filter((entry) => isOn(friendlyState(this._hass, entry.entity))).length;
      cards.push(this.summaryCard("Lumières", `${active}/${this._config.lights.entities.length} allumées`));
    }
    if (this._config.access.entities.length) {
      cards.push(this.summaryCard("Accès", `${this._config.access.entities.length} commandes`));
    }
    if (this._config.openings.entities.length) {
      const activeOpenings = this._config.openings.entities.filter((entry) => {
        const stateObj = friendlyState(this._hass, entry.entity);
        return stateObj && !isCover(entry, stateObj) && openingIsActive(entry, stateObj);
      }).length;
      cards.push(this.summaryCard("Ouvertures", `${activeOpenings} en cours`));
    }
    if (this._config.sound.zones.length) {
      cards.push(this.summaryCard("Son", `${this._config.sound.zones.length} zones`));
    }
    if (this._config.tv.zones.length) {
      cards.push(this.summaryCard("TV", `${this._config.tv.zones.length} zones`));
    }
    if (this._config.info.items.length) {
      cards.push(this.summaryCard("Infos", `${this._config.info.items.length} éléments`));
    }
    return `
      <section class="hero">
        <p class="hero-label">Interface murale iPad · LAN / PWA</p>
        <p class="hero-copy">Base visuelle Usvegliu réutilisable, sans logique location, adaptée à une maison pilotée par Home Assistant.</p>
      </section>
      <div class="summary-grid">${cards.join("")}</div>
    `;
  }

  summaryCard(label, value) {
    return `<article class="sheet summary-card"><div class="info-label">${escapeHtml(label)}</div><div class="info-value">${escapeHtml(value)}</div></article>`;
  }

  renderClimate() {
    const rows = this._config.climate.entities.map((entityId) => {
      const stateObj = friendlyState(this._hass, entityId);
      if (!stateObj) return "";
      const current = stateObj.attributes.current_temperature;
      const target = stateObj.attributes.temperature;
      return `
        <article class="control-card">
          <div class="control-top">
            <div class="control-name">${escapeHtml(nameFor(this._hass, entityId))}</div>
            <button class="power ${stateObj.state !== "off" ? "on" : ""}" data-action="toggle" data-entity="${entityId}">⏻</button>
          </div>
          <div class="control-meta">${escapeHtml(current != null ? `${formatNumber(current, 1)}°C ambiant` : stateObj.state)}</div>
          <div class="control-row">
            <button class="circle" data-action="climate-step" data-entity="${entityId}" data-extra="-1">−</button>
            <div class="setpoint">${escapeHtml(target != null ? `${formatNumber(target, 1)}°C` : "—")}</div>
            <button class="circle" data-action="climate-step" data-entity="${entityId}" data-extra="1">+</button>
          </div>
        </article>
      `;
    });
    return `<div class="panel-grid">${rows.join("") || this.empty("Aucune entité climate configurée.")}</div>`;
  }

  renderLights() {
    const groups = new Map();
    this._config.lights.entities.forEach((entry) => {
      const group = entry.group || "Autres";
      if (!groups.has(group)) groups.set(group, []);
      groups.get(group).push(entry);
    });
    const html = [...groups.entries()]
      .map(
        ([group, entries]) => `
          <section class="light-group">
            <p class="light-room-title">${escapeHtml(group)}</p>
            <div class="panel-grid">
              ${entries
                .map((entry) => {
                  const stateObj = friendlyState(this._hass, entry.entity);
                  if (!stateObj) return "";
                  return `
                    <article class="row-card">
                      <div>
                        <div class="control-name">${escapeHtml(entry.name || nameFor(this._hass, entry.entity))}</div>
                        <div class="control-meta">${escapeHtml(stateObj.state === "on" ? "Allumée" : "Éteinte")}</div>
                      </div>
                      <div class="row-actions">
                        <button class="chip" data-action="light-brightness" data-entity="${entry.entity}" data-extra="down">−</button>
                        <button class="power ${stateObj.state === "on" ? "on" : ""}" data-action="toggle" data-entity="${entry.entity}">⏻</button>
                        <button class="chip" data-action="light-brightness" data-entity="${entry.entity}" data-extra="up">+</button>
                      </div>
                    </article>
                  `;
                })
                .join("")}
            </div>
          </section>
        `
      )
      .join("");
    return html || this.empty("Aucune lumière configurée.");
  }

  renderAccess() {
    const rows = this._config.access.entities
      .map((entry) => {
        const stateObj = friendlyState(this._hass, entry.entity);
        if (!stateObj) return "";
        const domain = domainOf(entry.entity);
        let label = stateObj.state;
        let action = "toggle";
        if (domain === "lock") {
          label = stateObj.state === "locked" ? "Fermée" : "Ouverte";
          action = "lock-toggle";
        } else if (domain === "cover") {
          label = stateObj.state === "open" ? "Ouvert" : "Fermé";
          action = "cover-toggle";
        } else if (domain === "switch") {
          label = stateObj.state === "on" ? "Actif" : "Inactif";
        }
        return `
          <article class="row-card">
            <div>
              <div class="control-name">${escapeHtml(entry.name || nameFor(this._hass, entry.entity))}</div>
              <div class="control-meta">${escapeHtml(label)}</div>
            </div>
            <button class="access-action ${isOn(stateObj) ? "filled" : ""}" data-action="${action}" data-entity="${entry.entity}">
              ${escapeHtml(domain === "lock" ? (stateObj.state === "locked" ? "Ouvrir" : "Fermer") : stateObj.state === "open" ? "Fermer" : "Ouvrir")}
            </button>
          </article>
        `;
      })
      .join("");
    return `<div class="panel-grid">${rows || this.empty("Aucun accès configuré.")}</div>`;
  }

  renderPool() {
    const tempState = friendlyState(this._hass, this._config.pool.temperature);
    const phState = friendlyState(this._hass, this._config.pool.ph);
    const lightRows = this._config.pool.lights
      .map((entry) => {
        const stateObj = friendlyState(this._hass, entry.entity);
        if (!stateObj) return "";
        return `
          <article class="row-card">
            <div>
              <div class="control-name">${escapeHtml(entry.name || nameFor(this._hass, entry.entity))}</div>
              <div class="control-meta">${escapeHtml(stateObj.state === "on" ? "Allumée" : "Éteinte")}</div>
            </div>
            <button class="power ${stateObj.state === "on" ? "on" : ""}" data-action="toggle" data-entity="${entry.entity}">⏻</button>
          </article>
        `;
      })
      .join("");
    return `
      <div class="stack">
        ${(tempState || phState)
          ? `<section class="sheet pool-sheet">
              <div class="pool-hero">
                <div>
                  <div class="info-label">Eau</div>
                  <div class="pool-value">${escapeHtml(tempState ? formatTemp(tempState) : "—")}</div>
                </div>
                <div>
                  <div class="info-label">pH</div>
                  <div class="pool-value small">${escapeHtml(phState ? formatNumber(phState.state, 1) : "—")}</div>
                </div>
              </div>
            </section>`
          : ""}
        ${lightRows ? `<div class="panel-grid">${lightRows}</div>` : this.empty("Aucune donnée piscine configurée.")}
      </div>
    `;
  }

  renderOpenings() {
    const active = [];
    const controls = [];
    this._config.openings.entities.forEach((entry) => {
      const stateObj = friendlyState(this._hass, entry.entity);
      if (!stateObj) return;
      const shutter = isCover(entry, stateObj);
      const title = entry.name || nameFor(this._hass, entry.entity);
      if (!shutter && openingIsActive(entry, stateObj)) {
        active.push(`
          <article class="sheet summary-card">
            <div class="info-label">${escapeHtml(openingKindLabel(entry, stateObj))}</div>
            <div class="info-value">${escapeHtml(title)}</div>
          </article>
        `);
      }
      controls.push(`
        <article class="row-card">
          <div>
            <div class="control-name">${escapeHtml(title)}</div>
            <div class="control-meta">${escapeHtml(openingLabel(entry, stateObj))}</div>
          </div>
          ${
            shutter
              ? `<button class="access-action ${stateObj.state === "open" ? "filled" : ""}" data-action="cover-toggle" data-entity="${entry.entity}">
                  ${escapeHtml(stateObj.state === "open" ? "Fermer" : "Ouvrir")}
                </button>`
              : `<span class="opening-pill ${openingIsActive(entry, stateObj) ? "live" : ""}">
                  ${escapeHtml(openingIsActive(entry, stateObj) ? "Ouvert" : "Fermé")}
                </span>`
          }
        </article>
      `);
    });

    return `
      <div class="stack">
        <section>
          <p class="light-room-title">Ouvert actuellement</p>
          <div class="summary-grid">
            ${active.join("") || `<article class="sheet summary-card"><div class="info-value">Rien d’ouvert</div></article>`}
          </div>
        </section>
        <section>
          <p class="light-room-title">Gestion des ouvertures</p>
          <div class="panel-grid">
            ${controls.join("") || this.empty("Aucune ouverture configurée.")}
          </div>
        </section>
      </div>
    `;
  }

  renderSound() {
    const rows = this._config.sound.zones
      .map((entry) => {
        const stateObj = friendlyState(this._hass, entry.entity);
        if (!stateObj) return "";
        const volume = Math.round(Number(stateObj.attributes.volume_level || 0) * 100);
        return `
          <article class="sound-zone ${stateObj.state === "playing" ? "live" : ""}">
            <div class="sound-top">
              <div class="sound-name">${escapeHtml(entry.name || nameFor(this._hass, entry.entity))}</div>
              <button class="sound-status" data-action="media-toggle" data-entity="${entry.entity}">
                ${escapeHtml(speakerStatus(stateObj))}
              </button>
            </div>
            <div class="sound-vol">
              <button class="chip" data-action="media-volume" data-entity="${entry.entity}" data-extra="-0.05">−</button>
              <span>${escapeHtml(`${volume} %`)}</span>
              <button class="chip" data-action="media-volume" data-entity="${entry.entity}" data-extra="0.05">+</button>
              <button class="sound-mute" data-action="media-mute" data-entity="${entry.entity}">
                ${escapeHtml(stateObj.attributes.is_volume_muted ? "Son" : "Muet")}
              </button>
            </div>
          </article>
        `;
      })
      .join("");
    return `<div class="stack">${rows || this.empty("Aucune zone son configurée.")}</div>`;
  }

  renderTv() {
    const rows = this._config.tv.zones
      .map((entry) => {
        const stateObj = friendlyState(this._hass, entry.entity);
        if (!stateObj) return "";
        const volume = Math.round(Number(stateObj.attributes.volume_level || 0) * 100);
        return `
          <article class="control-card">
            <div class="control-top">
              <div class="control-name">${escapeHtml(entry.name || nameFor(this._hass, entry.entity))}</div>
              <button class="power ${isOn(stateObj) ? "on" : ""}" data-action="media-power" data-entity="${entry.entity}">⏻</button>
            </div>
            <div class="control-meta">${escapeHtml(isOn(stateObj) ? "Allumée" : "Éteinte")}</div>
            <div class="control-row">
              <button class="chip" data-action="media-volume" data-entity="${entry.entity}" data-extra="-0.05">−</button>
              <div class="setpoint">${escapeHtml(`${volume} %`)}</div>
              <button class="chip" data-action="media-volume" data-entity="${entry.entity}" data-extra="0.05">+</button>
            </div>
            <div class="tv-actions">
              <button class="chip wide" data-action="media-toggle" data-entity="${entry.entity}">Lecture / Pause</button>
              <button class="chip wide" data-action="media-mute" data-entity="${entry.entity}">Muet</button>
            </div>
          </article>
        `;
      })
      .join("");
    return `<div class="panel-grid">${rows || this.empty("Aucune zone TV configurée.")}</div>`;
  }

  renderInfo() {
    const rows = this._config.info.items
      .map((item) => {
        let value = item.value || "";
        if (item.entity) {
          const stateObj = friendlyState(this._hass, item.entity);
          value = stateObj?.state || "";
          const unit = stateObj?.attributes?.unit_of_measurement || "";
          if (unit && value) value = `${value} ${unit}`;
        }
        if (!item.label && !value) return "";
        return `
          <article class="sheet info-sheet">
            <div class="info-row">
              <div class="info-copy">
                <div class="info-label">${escapeHtml(item.label || nameFor(this._hass, item.entity))}</div>
                <div class="info-value">${escapeHtml(value || "—")}</div>
              </div>
            </div>
          </article>
        `;
      })
      .join("");
    return `<div class="stack">${rows || this.empty("Aucune information configurée.")}</div>`;
  }

  empty(message) {
    return `<p class="empty">${escapeHtml(message)}</p>`;
  }

  styles() {
    return `
      :host {
        --bg: #f1ebe2;
        --bg-deep: #ebe4d8;
        --paper: #f7f3ec;
        --dock: #f7f3ec;
        --ink: #2b241c;
        --ink-soft: #5a5147;
        --muted: #8a8074;
        --line: rgba(43, 36, 28, 0.1);
        --line-strong: rgba(43, 36, 28, 0.18);
        --bronze: #8d6a45;
        --shadow: 0 1px 0 rgba(43, 36, 28, 0.04), 0 18px 40px rgba(43, 36, 28, 0.07);
        --serif: "Iowan Old Style", Palatino, "Palatino Linotype", "Times New Roman", serif;
        --sans: "Avenir Next", "Segoe UI", ui-sans-serif, system-ui, -apple-system, "Helvetica Neue", sans-serif;
        --radius: 22px;
        display: block;
      }

      * { box-sizing: border-box; }

      ha-card {
        background: var(--bg);
        color: var(--ink);
        border-radius: 28px;
        box-shadow: none;
        overflow: hidden;
      }

      .shell {
        padding: 28px 22px 22px;
        background: var(--bg);
        font-family: var(--sans);
      }

      .brand,
      .hero {
        text-align: center;
      }

      .kicker,
      .hero-label,
      .info-label,
      .control-meta,
      .subtitle,
      .light-room-title,
      .sound-status {
        color: var(--muted);
        font-size: 11px;
        font-weight: 600;
        letter-spacing: 0.14em;
        text-transform: uppercase;
      }

      .title,
      .pool-value,
      .info-value,
      .control-name,
      .setpoint,
      .sound-name {
        font-family: var(--serif);
      }

      .title {
        margin: 8px 0 0;
        font-size: clamp(32px, 8vw, 40px);
        font-weight: 400;
        line-height: 1.12;
        letter-spacing: -0.02em;
      }

      .subtitle {
        margin: 10px 0 0;
      }

      .dock {
        display: flex;
        overflow: auto;
        gap: 8px;
        margin: 22px 0 28px;
        padding: 0 0 2px;
      }

      .dock-item,
      .chip,
      .access-action,
      .sound-mute,
      .circle,
      .power {
        appearance: none;
        border: 1px solid var(--line);
        background: var(--paper);
        color: var(--ink);
        cursor: pointer;
      }

      .dock-item {
        display: inline-flex;
        align-items: center;
        gap: 8px;
        padding: 10px 16px;
        border-radius: 999px;
        white-space: nowrap;
        font: inherit;
        color: var(--muted);
      }

      .dock-item.on {
        color: var(--ink);
        box-shadow: var(--shadow);
      }

      .hero {
        margin-bottom: 20px;
      }

      .hero-copy,
      .empty {
        margin: 10px 0 0;
        color: var(--ink-soft);
        line-height: 1.5;
      }

      .summary-grid,
      .panel-grid {
        display: grid;
        grid-template-columns: 1fr;
        gap: 12px;
      }

      .stack {
        display: flex;
        flex-direction: column;
        gap: 12px;
      }

      .sheet,
      .control-card,
      .row-card,
      .sound-zone {
        background: var(--paper);
        border: 1px solid var(--line);
        border-radius: var(--radius);
        box-shadow: var(--shadow);
      }

      .sheet,
      .control-card {
        padding: 18px 20px;
      }

      .summary-card .info-value {
        margin-top: 6px;
        font-size: 24px;
        line-height: 1.2;
      }

      .control-card {
        display: flex;
        flex-direction: column;
        gap: 14px;
      }

      .control-top,
      .control-row,
      .pool-hero,
      .sound-top,
      .sound-vol,
      .info-row,
      .row-card,
      .row-actions,
      .tv-actions {
        display: flex;
        align-items: center;
        gap: 12px;
      }

      .control-top,
      .info-row,
      .row-card {
        justify-content: space-between;
      }

      .control-name,
      .sound-name {
        font-size: 22px;
        line-height: 1.2;
      }

      .control-meta {
        letter-spacing: 0.08em;
      }

      .setpoint,
      .pool-value {
        font-size: 42px;
        line-height: 1;
      }

      .pool-value.small {
        font-size: 30px;
      }

      .circle,
      .power {
        width: 44px;
        height: 44px;
        border-radius: 999px;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        font-size: 20px;
      }

      .power.on {
        background: var(--ink);
        border-color: var(--ink);
        color: var(--paper);
      }

      .chip,
      .access-action,
      .sound-mute {
        min-height: 40px;
        padding: 0 14px;
        border-radius: 999px;
        font: inherit;
      }

      .chip.wide {
        flex: 1 1 0;
      }

      .opening-pill {
        min-width: 88px;
        text-align: center;
        padding: 10px 14px;
        border-radius: 999px;
        background: var(--bg-deep);
        color: var(--muted);
        font-size: 12px;
        font-weight: 600;
        letter-spacing: 0.08em;
        text-transform: uppercase;
      }

      .opening-pill.live {
        background: rgba(141, 106, 69, 0.14);
        color: var(--ink);
      }

      .access-action.filled {
        background: var(--ink);
        color: var(--paper);
        border-color: var(--ink);
      }

      .row-card,
      .sound-zone {
        padding: 16px 18px;
      }

      .light-group + .light-group {
        margin-top: 16px;
      }

      .light-room-title {
        margin: 0 0 8px;
      }

      .sound-zone.live {
        border-color: rgba(90, 117, 130, 0.3);
      }

      .sound-vol span {
        min-width: 56px;
        text-align: center;
        font-family: var(--serif);
        font-size: 20px;
      }

      .info-sheet {
        padding: 6px 20px;
      }

      .info-row {
        padding: 12px 0;
      }

      .info-value {
        margin-top: 6px;
        font-size: 28px;
        line-height: 1.15;
      }

      @media (min-width: 820px) {
        .summary-grid,
        .panel-grid {
          grid-template-columns: 1fr 1fr;
        }
      }
    `;
  }
}

class HaWallPanelCardEditor extends HTMLElement {
  setConfig(config) {
    this._config = normalizeConfig(config);
    if (!this.shadowRoot) {
      this.attachShadow({ mode: "open" });
    }
    this.render();
  }

  set hass(hass) {
    this._hass = hass;
    this.render();
  }

  render() {
    if (!this.shadowRoot || !this._config || !this._hass) return;
    this.shadowRoot.innerHTML = `
      <style>${EDITOR_STYLES}</style>
      <div class="editor">
        <div class="field-grid">
          <label><span>Titre</span><input data-field="title" value="${escapeHtml(this._config.title)}"></label>
          <label><span>Sous-titre</span><input data-field="subtitle" value="${escapeHtml(this._config.subtitle)}"></label>
          <label><span>Greeting</span><input data-field="greeting" value="${escapeHtml(this._config.greeting)}"></label>
          <label class="wide"><span>Ordre des onglets</span><input data-field="tab_order" value="${escapeHtml(this._config.tab_order.join(", "))}"></label>
        </div>
        ${this.climateSection()}
        ${this.entityListSection("Lumières", "lights.entities", this._config.lights.entities, ["light"])}
        ${this.entityListSection("Accès", "access.entities", this._config.access.entities, ["lock", "cover", "switch", "button"])}
        ${this.entityListSection("Ouvertures", "openings.entities", this._config.openings.entities, ["binary_sensor", "cover", "sensor"], true)}
        ${this.poolSection()}
        ${this.entityListSection("Zones son", "sound.zones", this._config.sound.zones, ["media_player"], true)}
        ${this.entityListSection("Zones TV", "tv.zones", this._config.tv.zones, ["media_player"], true)}
        ${this.infoSection()}
      </div>
    `;
    this.bindEditor();
  }

  poolSection() {
    return `
      <section class="section">
        <h3>Pool</h3>
        <div class="field-grid">
          ${this.entityPicker("pool.temperature", this._config.pool.temperature, ["sensor"], "Température")}
          ${this.entityPicker("pool.ph", this._config.pool.ph, ["sensor"], "pH")}
        </div>
        ${this.entityListSection("Lumières pool", "pool.lights", this._config.pool.lights, ["light"], true, true)}
      </section>
    `;
  }

  climateSection() {
    return `
      <section class="section">
        <h3>Climate</h3>
        <div class="list">
          ${this._config.climate.entities
            .map(
              (entity, index) => `
                <div class="row compact">
                  ${this.entityPicker(`climate.entities.${index}`, entity, ["climate"], "Entité")}
                  <button data-remove-path="climate.entities" data-index="${index}">Supprimer</button>
                </div>
              `
            )
            .join("")}
        </div>
        <button data-add-climate>Ajouter</button>
      </section>
    `;
  }

  infoSection() {
    return `
      <section class="section">
        <h3>Infos</h3>
        <div class="list">
          ${this._config.info.items
            .map(
              (item, index) => `
                <div class="row info-row">
                  <input data-info-label="${index}" placeholder="Label" value="${escapeHtml(item.label)}">
                  <input data-info-value="${index}" placeholder="Valeur fixe (optionnel)" value="${escapeHtml(item.value)}">
                  ${this.entityPicker(`info.items.${index}.entity`, item.entity, ["sensor", "input_text", "text"], "Entité")}
                  <button data-remove-info="${index}">Supprimer</button>
                </div>
              `
            )
            .join("")}
        </div>
        <button data-add-info>Ajouter une info</button>
      </section>
    `;
  }

  entityListSection(title, path, entries, domains, withName = false, compact = false) {
    return `
      <section class="section">
        <h3>${escapeHtml(title)}</h3>
        <div class="list">
          ${entries
            .map((entry, index) => {
              const normalized = normalizeEntry(entry) || { entity: "", name: "", group: "" };
              return `
                <div class="row ${compact ? "compact" : ""}">
                  ${this.entityPicker(`${path}.${index}.entity`, normalized.entity, domains, "Entité")}
                  ${withName || path.includes("lights.entities") || path.includes("access.entities") || path.includes("openings.entities")
                    ? `<input data-name-path="${path}.${index}.name" placeholder="Nom affiché (optionnel)" value="${escapeHtml(normalized.name || "")}">`
                    : ""}
                  ${path.includes("lights.entities")
                    ? `<input data-group-path="${path}.${index}.group" placeholder="Groupe / pièce" value="${escapeHtml(normalized.group || "")}">`
                    : ""}
                  ${path.includes("openings.entities")
                    ? `<input data-type-path="${path}.${index}.type" placeholder="Type: window / door / baie / shutter" value="${escapeHtml(normalized.type || "")}">`
                    : ""}
                  <button data-remove-path="${path}" data-index="${index}">Supprimer</button>
                </div>
              `;
            })
            .join("")}
        </div>
        <button data-add-path="${path}">Ajouter</button>
      </section>
    `;
  }

  entityPicker(path, value, domains, label) {
    return `
      <label class="picker">
        <span>${escapeHtml(label)}</span>
        <ha-entity-picker
          data-path="${path}"
          data-domains="${escapeHtml(domains.join(","))}"
        ></ha-entity-picker>
      </label>
    `;
  }

  bindEditor() {
    this.shadowRoot.querySelectorAll("input[data-field]").forEach((input) => {
      input.addEventListener("change", () => {
        if (input.dataset.field === "tab_order") {
          this._config.tab_order = input.value
            .split(",")
            .map((item) => item.trim())
            .filter((item) => TAB_META[item]);
        } else {
          this._config[input.dataset.field] = input.value;
        }
        this.emitChange();
      });
    });

    this.shadowRoot.querySelectorAll("ha-entity-picker[data-path]").forEach((picker) => {
      picker.hass = this._hass;
      picker.value = getByPath(this._config, picker.dataset.path) || "";
      picker.includeDomains = (picker.dataset.domains || "").split(",").filter(Boolean);
      picker.allowCustomEntity = true;
      picker.addEventListener("value-changed", (event) => {
        setByPath(this._config, picker.dataset.path, event.detail.value || "");
        this.emitChange();
      });
    });

    this.shadowRoot.querySelectorAll("[data-name-path]").forEach((input) => {
      input.addEventListener("change", () => {
        setByPath(this._config, input.dataset.namePath, input.value);
        this.emitChange();
      });
    });

    this.shadowRoot.querySelectorAll("[data-group-path]").forEach((input) => {
      input.addEventListener("change", () => {
        setByPath(this._config, input.dataset.groupPath, input.value);
        this.emitChange();
      });
    });

    this.shadowRoot.querySelectorAll("[data-type-path]").forEach((input) => {
      input.addEventListener("change", () => {
        setByPath(this._config, input.dataset.typePath, input.value);
        this.emitChange();
      });
    });

    this.shadowRoot.querySelectorAll("[data-info-label]").forEach((input) => {
      input.addEventListener("change", () => {
        const item = this._config.info.items[Number(input.dataset.infoLabel)];
        item.label = input.value;
        this.emitChange();
      });
    });

    this.shadowRoot.querySelectorAll("[data-info-value]").forEach((input) => {
      input.addEventListener("change", () => {
        const item = this._config.info.items[Number(input.dataset.infoValue)];
        item.value = input.value;
        this.emitChange();
      });
    });

    this.shadowRoot.querySelectorAll("[data-add-path]").forEach((button) => {
      button.addEventListener("click", () => {
        const path = button.dataset.addPath;
        const list = getByPath(this._config, path);
        list.push({ entity: "", name: "", group: "" });
        this.emitChange(true);
      });
    });

    const addClimate = this.shadowRoot.querySelector("[data-add-climate]");
    if (addClimate) {
      addClimate.addEventListener("click", () => {
        this._config.climate.entities.push("");
        this.emitChange(true);
      });
    }

    this.shadowRoot.querySelectorAll("[data-remove-path]").forEach((button) => {
      button.addEventListener("click", () => {
        const list = getByPath(this._config, button.dataset.removePath);
        list.splice(Number(button.dataset.index), 1);
        this.emitChange(true);
      });
    });

    const addInfo = this.shadowRoot.querySelector("[data-add-info]");
    if (addInfo) {
      addInfo.addEventListener("click", () => {
        this._config.info.items.push({ label: "", entity: "", value: "" });
        this.emitChange(true);
      });
    }

    this.shadowRoot.querySelectorAll("[data-remove-info]").forEach((button) => {
      button.addEventListener("click", () => {
        this._config.info.items.splice(Number(button.dataset.removeInfo), 1);
        this.emitChange(true);
      });
    });
  }

  emitChange(rerender = false) {
    this.dispatchEvent(
      new CustomEvent("config-changed", {
        detail: { config: normalizeConfig(this._config) },
        bubbles: true,
        composed: true,
      })
    );
    if (rerender) {
      this.setConfig(this._config);
    }
  }
}

function getByPath(object, path) {
  return path.split(".").reduce((acc, key) => {
    if (acc == null) return undefined;
    return /^\d+$/.test(key) ? acc[Number(key)] : acc[key];
  }, object);
}

function setByPath(object, path, value) {
  const keys = path.split(".");
  const last = keys.pop();
  const target = keys.reduce((acc, key) => (/^\d+$/.test(key) ? acc[Number(key)] : acc[key]), object);
  if (!target || last == null) return;
  if (/^\d+$/.test(last)) target[Number(last)] = value;
  else target[last] = value;
}

const EDITOR_STYLES = `
  :host { display:block; }
  .editor { display:flex; flex-direction:column; gap:20px; }
  .section { border:1px solid rgba(43, 36, 28, 0.12); border-radius:16px; padding:16px; }
  .section h3 { margin:0 0 12px; }
  .field-grid, .list { display:flex; flex-direction:column; gap:12px; }
  .row { display:grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr) auto; gap:10px; align-items:end; }
  .row.compact { grid-template-columns: minmax(0, 1fr) minmax(0, 1fr) auto; }
  .picker, label { display:flex; flex-direction:column; gap:6px; }
  .wide { grid-column:1 / -1; }
  input, button { font:inherit; }
  input { min-height:40px; padding:8px 10px; border-radius:10px; border:1px solid rgba(43, 36, 28, 0.2); }
  button { min-height:40px; padding:0 12px; border-radius:999px; border:1px solid rgba(43, 36, 28, 0.2); background:transparent; cursor:pointer; }
`;

if (!customElements.get(CARD_TAG)) {
  customElements.define(CARD_TAG, HaWallPanelCard);
}

if (!customElements.get(EDITOR_TAG)) {
  customElements.define(EDITOR_TAG, HaWallPanelCardEditor);
}

window.customCards = window.customCards || [];
window.customCards.push({
  type: CARD_TAG,
  name: "HA Wall Panel Card",
  description: "Interface murale Home Assistant inspirée de l'UI Maison Usvegliu.",
});
