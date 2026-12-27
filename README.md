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
4. Pour l’ordre d’affichage : **Ordre des lumières** et **Ordre des ouvertures**, une entité par ligne
5. Si aucune lumière n’est variable : décoche **Afficher la variation des lumières**
5. Valider

> HACS → Update vers **0.1.4+** puis redémarrer HA si tu ne vois pas ces champs.

## Ouvrir l’interface tablette

1. Outils de développement → **Services**
2. Service : `ha_home_ui.house_link`
3. Cocher **Retourner la réponse** (ou équivalent) → **Exécuter**
4. Copier le champ `url` de la réponse JSON

Aussi :
- notification **HA Home UI — lien tablette**
- capteurs **Lien tablette** / **Chemin tablette** / **Token tablette**

Format :

```text
http://<IP-HA>:8123/ha_home_ui/house/<token>
```

Sur l’iPad (Wi‑Fi maison) : ouvrir le lien → Partager → Sur l’écran d’accueil.

`rotate: true` régénère le token.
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
- Ouvertures (tuiles illustrées ; baie + volet regroupés ; portail et garage : ouvrir/fermer avec confirmation)
- Son (zones nommées)
- TV (slots nommés + télécommande)
- Piscine (si entités présentes)
- Infos minimales

## Cohabitation Usvegliu

`ha_home_ui` et `usvegliu` peuvent tourner ensemble (domaines / URLs / stockage séparés).
Sur l’iPad mural, utilise uniquement le lien `ha_home_ui`.
