# HA Home UI

Intégration Home Assistant `ha_home_ui` : interface Maison pour tablette murale iPad (LAN / PWA).

Basée sur le look & feel de l’app Maison Usvegliu, sans logique location.

## Installation HACS (recommandé)

1. HACS → **Integrations** → menu `⋮` → **Custom repositories**
2. Repository :
   ```text
   https://github.com/nicdive/HA-home-ui
   ```
3. Category : **Integration**
4. Ajouter, puis chercher **HA Home UI** → **Download**
5. Redémarrer Home Assistant
6. Paramètres → Appareils & services → **Ajouter une intégration** → **HA Home UI**

> HACS installe depuis une **release GitHub**. Après merge sur `main`, crée une release `v0.1.0` (tag = version du `manifest.json`).

## Installation manuelle

1. Copier `custom_components/ha_home_ui/` dans `/config/custom_components/ha_home_ui/`
2. Redémarrer Home Assistant
3. Ajouter l’intégration **HA Home UI**

## Configuration

1. Dans les options de l’intégration, sélectionner les entités (clim, lumières, accès, TV, son, piscine…)
2. Appeler le service `ha_home_ui.house_link` pour obtenir le lien tablette

## Lien tablette iPad

Ouvrir sur le Wi‑Fi de la maison :

```text
http://<IP-HA>:8123/ha_home_ui/house/<token>
```

Puis sur iPad : Partager → Sur l’écran d’accueil.

Le token est stable. Le service `ha_home_ui.house_link` avec `rotate: true` le régénère.

## Sécurité

- token dans l’URL
- accès refusé hors LAN
- aucune session admin HA côté navigateur
- chaque `entity_id` est vérifié contre l’allow-list avant commande

## Pages

- Accueil
- Clim
- Lumières (allumés + tout éteindre + scènes)
- Accès
- Son (zones nommées)
- TV (slots nommés + télécommande)
- Piscine (si entités présentes)
- Infos minimales
