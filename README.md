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

## Choisir les entités

1. Paramètres → **Appareils & services** → **HA Home UI**
2. **Configurer** (roue dentée)
3. Un **seul écran** : clim, lumières, accès, ouvertures, caméras, piscine, TV (4), son (6)…
4. Valider

> HACS → Update vers **0.1.4+** puis redémarrer HA si tu ne vois pas ces champs.

## Ouvrir l’interface tablette

Après installation, une **notification** Home Assistant affiche le lien.

Sinon :

1. Ouvrir l’entité **Lien tablette** (capteur créé par l’intégration)
2. Ou Developer Tools → Services → `ha_home_ui.house_link` → Call

Sur l’iPad (Wi‑Fi maison) :

```text
http://<IP-HA>:8123/ha_home_ui/house/<token>
```

Puis : Partager → Sur l’écran d’accueil.

Le token est stable. `ha_home_ui.house_link` avec `rotate: true` le régénère.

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

## Cohabitation Usvegliu

`ha_home_ui` et `usvegliu` peuvent tourner ensemble (domaines / URLs / stockage séparés).
Sur l’iPad mural, utilise uniquement le lien `ha_home_ui`.
