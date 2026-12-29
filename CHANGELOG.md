# Changelog

All notable changes to the Pantrist HA Integration are recorded here.
Generated from Conventional Commits by [standard-version](https://github.com/conventional-changelog/standard-version).


## [0.1.11](https://github.com/Pantrist-dev/pantrist-ha-integration/compare/v0.1.10...v0.1.11) (2026-12-29)

### Bug Fixes

* address the HACS review ([e9dff0b](https://github.com/Pantrist-dev/pantrist-ha-integration/commit/e9dff0bdd6b86d18042a3dae23dac9c1373b02ff))
* ask to sign in again when a write is refused with a 401 ([3e14be7](https://github.com/Pantrist-dev/pantrist-ha-integration/commit/3e14be71f1bc80350bc2e0fe32d0ae8fcfbee355))

### Refactoring

* one list per entry in the code too, and run the tests in CI ([626b9f0](https://github.com/Pantrist-dev/pantrist-ha-integration/commit/626b9f05d84b459e2c16cce2b2cdc190e697e6a6))

## [0.1.10](https://github.com/Pantrist-dev/pantrist-ha-integration/compare/v0.1.9...v0.1.10) (2026-12-28)

### Bug Fixes

* **categories:** clearer German and Polish names for pasta and grains ([d57460f](https://github.com/Pantrist-dev/pantrist-ha-integration/commit/d57460fbca3243676a86241c742b2eea8075c86b))
* **categories:** tell pasta and cereals apart by name ([355379e](https://github.com/Pantrist-dev/pantrist-ha-integration/commit/355379eb4100a993e482f97be3a6a3cf1784161f))

### Documentation

* HACS needs a GitHub release, not only a tag ([638d08c](https://github.com/Pantrist-dev/pantrist-ha-integration/commit/638d08cdc83b448de635b017a92a91a2ee94d9d4))
* npm run release creates the GitHub release itself ([c4da443](https://github.com/Pantrist-dev/pantrist-ha-integration/commit/c4da4438426143b7048db0277b38ce714763146b))

## [0.1.9](https://github.com/Pantrist-dev/pantrist-ha-integration/compare/v0.1.8...v0.1.9) (2026-11-03)

### Features

* **pantry:** expose stock batches and category names ([8342b9c](https://github.com/Pantrist-dev/pantrist-ha-integration/commit/8342b9c9569722e2bd669cf3b03ebb855870b3e0)), closes [#32](https://github.com/Pantrist-dev/pantrist-ha-integration/issues/32), references [#31](https://github.com/Pantrist-dev/pantrist-ha-integration/issues/31)
* **sensor:** show the emergency supply ([15d7d35](https://github.com/Pantrist-dev/pantrist-ha-integration/commit/15d7d35dd41dee33e541bf1d971f9016db7b2876)), closes [#31](https://github.com/Pantrist-dev/pantrist-ha-integration/issues/31)

### Bug Fixes

* **auth:** ask to sign in again when Pantrist refuses the refresh token ([65aaf7e](https://github.com/Pantrist-dev/pantrist-ha-integration/commit/65aaf7ee7fa2b663bf6a6624bd0222f23b0fc67b))

### Documentation

* show the dashboard at the top of the README ([1902143](https://github.com/Pantrist-dev/pantrist-ha-integration/commit/190214349af856fa57932ecf0058ee5fa105a30c))

## [0.1.8](https://github.com/Pantrist-dev/pantrist-ha-integration/compare/v0.1.7...v0.1.8) (2026-10-29)

### Features

* **pantry:** expose each item's minimum stock ([fab12cc](https://github.com/Pantrist-dev/pantrist-ha-integration/commit/fab12cc0b2a56e33af136652fcb04208b80bdd41)), closes [#30](https://github.com/Pantrist-dev/pantrist-ha-integration/issues/30)
* **services:** add update_pantry_item ([bcbee31](https://github.com/Pantrist-dev/pantrist-ha-integration/commit/bcbee316b44ae1685583474c5af18b7dd9fc60a2))
* **units:** show amounts with the list's units, like the app ([03a39d0](https://github.com/Pantrist-dev/pantrist-ha-integration/commit/03a39d04e4446a9a17f56e3bcba403de95e60c19))

## [0.1.7](https://github.com/Pantrist-dev/pantrist-ha-integration/compare/v0.1.6...v0.1.7) (2026-10-28)

### Features

* **low-stock:** count a minimum in content ([25592d0](https://github.com/Pantrist-dev/pantrist-ha-integration/commit/25592d08625ba8730dfbf8bcc3c28100344b83b0))

## [0.1.6](https://github.com/Pantrist-dev/pantrist-ha-integration/compare/v0.1.5...v0.1.6) (2026-10-02)

### Bug Fixes

* stop a network blip looking like a dead account ([2ebcc97](https://github.com/Pantrist-dev/pantrist-ha-integration/commit/2ebcc971d9dd408e964fcfd0f4856b99710720b4))

### Documentation

* point HACS badge and repo notes to pantrist-ha-integration ([ec2dba6](https://github.com/Pantrist-dev/pantrist-ha-integration/commit/ec2dba68874922d57126af243c12f5df87523cfb))

### [0.1.5](https://github.com/Pantrist-dev/pantrist-ha-addon/compare/v0.1.4...v0.1.5) (2026-06-25)


### Bug Fixes

* **api:** build SSL context off-loop to stop blocking-call setup crash ([7b0d7b7](https://github.com/Pantrist-dev/pantrist-ha-addon/commit/7b0d7b7d38e1796bd1e18ad1e2ca96ec6569dce6))

### [0.1.4](https://github.com/Pantrist-dev/pantrist-ha-addon/compare/v0.1.3...v0.1.4) (2026-06-23)


### Bug Fixes

* **socket:** close engineio aiohttp session in case of error ([9bdedf0](https://github.com/Pantrist-dev/pantrist-ha-addon/commit/9bdedf0622a1571b23b0c5d1eb808010c8b122d7))

### [0.1.3](https://github.com/Pantrist-dev/pantrist-ha-addon/compare/v0.1.2...v0.1.3) (2026-06-02)


### Features

* **services:** add search_pantry_items response action ([8c2c449](https://github.com/Pantrist-dev/pantrist-ha-addon/commit/8c2c449b3e75a46bd72e23cdd9bbe6a7889f17f4))
* **services:** include content_volume and brand in search results ([9a1806e](https://github.com/Pantrist-dev/pantrist-ha-addon/commit/9a1806e4549fae517acbb06abfa9d46a38292a3d))
* **services:** look up pantry items by name in change_pantry_item_amount ([0b8c794](https://github.com/Pantrist-dev/pantrist-ha-addon/commit/0b8c794560add659e7f6fe7fe2a3f80474918cd7))


### Refactoring

* **services:** drop legacy unit_id from change_pantry_item_amount ([1bf91fb](https://github.com/Pantrist-dev/pantrist-ha-addon/commit/1bf91fbae83bb8475123469aef8bf42a7fbbddab))

### [0.1.2](https://github.com/Pantrist-dev/pantrist-ha-integration/compare/v0.1.1...v0.1.2) (2026-05-27)


### Bug Fixes

* **logo:** add hDPI logo ([b378da3](https://github.com/Pantrist-dev/pantrist-ha-integration/commit/b378da372a194288097ff95bffcc46874116d652))

### [0.1.1](https://github.com/Pantrist-dev/pantrist-ha-integration/compare/v0.1.0...v0.1.1) (2026-05-26)


### Bug Fixes

* **calendar:** display amount correctly ([4188357](https://github.com/Pantrist-dev/pantrist-ha-integration/commit/418835733fd3d231e42535060f39e1a4a4adb8e8))
* **coordinator:** disable socketio internal reconnect to refresh tokens ([0217e02](https://github.com/Pantrist-dev/pantrist-ha-integration/commit/0217e022c3fbdfc8cff090eefae03fc2d79a88e2))
* **pantry-values:** use localized item name ([e52984f](https://github.com/Pantrist-dev/pantrist-ha-integration/commit/e52984f5c49e42eb3cc1a08506ff547380d4d0b0))

## 0.1.0 (2026-05-22)


### Features

* **autoRestock:** wire the per-request flag through HA + NFC blueprint ([4c9c6a2](https://github.com/Pantrist-dev/pantrist-ha-integration/commit/4c9c6a2705a1339662e83ecb541fd46ea450d8f1))
* **barcode-adding:** use new add-by-barcode method ([970df1a](https://github.com/Pantrist-dev/pantrist-ha-integration/commit/970df1a3a7660f9969e2ea6e1b55bf62033abe72))
* **blueprints:** NFC tag → consume pantry item ([f091f09](https://github.com/Pantrist-dev/pantrist-ha-integration/commit/f091f09c54a34ebcb8019b6bd090ce32913aee49))
* **blueprints:** ship 3 ready-to-import blueprints + dashboard card snippet ([a87f7fa](https://github.com/Pantrist-dev/pantrist-ha-integration/commit/a87f7fad6390120e3fd037f7ae8e5ac91bda45c7))
* **config_flow:** use the actual list name as entry title ([de227bf](https://github.com/Pantrist-dev/pantrist-ha-integration/commit/de227bf7a47b9a4fa924043c717ba66db101e325))
* **config-flow:** support reconfigure flow ([6f9f6f9](https://github.com/Pantrist-dev/pantrist-ha-integration/commit/6f9f6f92cf9c6c586eaadae1cb09f815ecbd4066))
* **diagnostics:** per-list status + redacted entry config ([3b5e165](https://github.com/Pantrist-dev/pantrist-ha-integration/commit/3b5e165703b4cbd348eb63289cf4527b6febd73c))
* **entities,coordinator:** pantry-amount number, latest-item image, ([b304def](https://github.com/Pantrist-dev/pantrist-ha-integration/commit/b304defb3b6d9e270bf3116ed5d3212a7393a484))
* **entities:** add binary sensors, next-expiration timestamp, calendar ([c82a123](https://github.com/Pantrist-dev/pantrist-ha-integration/commit/c82a123b76670be0ef65ae446df4bbeefadd4e7f))
* generate Python addon client from OpenAPI spec ([8d8e1ad](https://github.com/Pantrist-dev/pantrist-ha-integration/commit/8d8e1ade83fb83a3e70800b3a901ab7d8a95fc15))
* **ha-addon:** add Credentials persistence module + pytest setup ([b3198ea](https://github.com/Pantrist-dev/pantrist-ha-integration/commit/b3198ea606cce19c46343528676ba6d43883b432))
* **ha-addon:** add ingress UI with OAuth start/callback/disconnect ([eb97598](https://github.com/Pantrist-dev/pantrist-ha-integration/commit/eb97598ba2bfe666ab519aa96552a21de892e37d))
* **ha-addon:** add OAuth PKCE flow ([e55f415](https://github.com/Pantrist-dev/pantrist-ha-integration/commit/e55f4150da0abf35ddbd282116f6adce84a14a5e))
* **ha-addon:** add PantristSession lifecycle wrapper ([bd24726](https://github.com/Pantrist-dev/pantrist-ha-integration/commit/bd24726b568ef644110f50a4b978c65b5d143cd0))
* **ha-addon:** add persistent_notification helper ([78300b8](https://github.com/Pantrist-dev/pantrist-ha-integration/commit/78300b88d502b2b172185a24f4d0fec697e0097f))
* **ha-addon:** enable ingress, remove static-token config keys ([05ce879](https://github.com/Pantrist-dev/pantrist-ha-integration/commit/05ce879ba10c699a1b71b6dc9a8b025418b9f029))
* **ha-addon:** extract aiohttp service server ([e32d581](https://github.com/Pantrist-dev/pantrist-ha-integration/commit/e32d5810fbc21c916138d87d122192f51298757d))
* **ha-addon:** Home Assistant addon for Pantrist ([d4e0482](https://github.com/Pantrist-dev/pantrist-ha-integration/commit/d4e0482242448f5e649ac4251b86864564b9e99f))
* **ha-addon:** on 3 consecutive 401s invoke failure callback ([292167b](https://github.com/Pantrist-dev/pantrist-ha-integration/commit/292167bd7fc902cfe21f39a41102d40e47377ced))
* **ha-addon:** rewrite main.py for two-phase bootstrap ([5eb27a0](https://github.com/Pantrist-dev/pantrist-ha-integration/commit/5eb27a0264486177910b8a396bf03d9db90fd36a))
* **integration:** use generated OpenAPI client + restore barcode/pantry-add services ([3a012f9](https://github.com/Pantrist-dev/pantrist-ha-integration/commit/3a012f9fc61e749709b7876973829d7847f78941))
* **list-manager:** dynamic + stale device handling ([2a096e8](https://github.com/Pantrist-dev/pantrist-ha-integration/commit/2a096e8ed081304750aff33b5e33921d944685c3))
* **list-manager:** push-driven list:added / list:removed + ([2236007](https://github.com/Pantrist-dev/pantrist-ha-integration/commit/2236007acc7cb558f015fbc29bb1824900a97797))
* **list-manager:** socket-driven rename + delete ([760dae1](https://github.com/Pantrist-dev/pantrist-ha-integration/commit/760dae104fdf629d1d4007e47235e753662e536b))
* make the addon findable from HA ([405fbe5](https://github.com/Pantrist-dev/pantrist-ha-integration/commit/405fbe5ce7f275160916f964f95d81b7bd5253b9))
* **multi-list:** one device per Pantrist list, no more per-list OAuth ([3ba1c78](https://github.com/Pantrist-dev/pantrist-ha-integration/commit/3ba1c78c69b5141df1e9e5ca55954f112c2ddbdc))
* **oauth:** pre-register the PKCE implementation — no manual setup ([155a6ef](https://github.com/Pantrist-dev/pantrist-ha-integration/commit/155a6efd2bb2805fb84db838846970f2399bd06b))
* **quality-scale:** close every Bronze tier gap ([ef36abc](https://github.com/Pantrist-dev/pantrist-ha-integration/commit/ef36abc635283e3be53f5af46bfcb23f57472b19))
* **quality-scale:** entity-category + exception-translations ([1c3513a](https://github.com/Pantrist-dev/pantrist-ha-integration/commit/1c3513a04a6d84e084f957ccb985fcac36c2f48b))
* ship brand icons in the integration's brand directory ([9c355c1](https://github.com/Pantrist-dev/pantrist-ha-integration/commit/9c355c1935fff81397dc0c7591b1ed7277c9abff))
* simplify oauth flow ++ display amount string correctly ([5f1556e](https://github.com/Pantrist-dev/pantrist-ha-integration/commit/5f1556e06687c949d29683cb6e7fb35636ab2932))
* **todo:** expose each shopping list as an HA todo entity ([9914cef](https://github.com/Pantrist-dev/pantrist-ha-integration/commit/9914cefc6946e90891113d479c20b697b1e452fb))


### Bug Fixes

* **blueprint:** low_stock_auto_add skips items already on the shopping list ([3e87080](https://github.com/Pantrist-dev/pantrist-ha-integration/commit/3e870806d4f0026f67bdce0b1f7921d4923fd9f2))
* **build:** add build instructions for python ([dbc25e2](https://github.com/Pantrist-dev/pantrist-ha-integration/commit/dbc25e21275f233024ef4a02748bbc2ed8d6e2dd))
* **build:** enerate openapi client ([ba02b00](https://github.com/Pantrist-dev/pantrist-ha-integration/commit/ba02b00c96a389079c6c1b1463a62484e57089e8))
* **build:** regenerate openapi client ([e2d51a2](https://github.com/Pantrist-dev/pantrist-ha-integration/commit/e2d51a2d579931311f042d51529e8f1ab8140aee))
* correct minimum Home Assistant version in hacs.json ([777a560](https://github.com/Pantrist-dev/pantrist-ha-integration/commit/777a560ca1cb904034a258f08ea9b8b8618f30a6))
* **entities:** YYYY-MM-DD best-before format + correct unit semantics ([35f9963](https://github.com/Pantrist-dev/pantrist-ha-integration/commit/35f99637dd3b079ad51dfb59404522d0b03980cb))
* **ha-addon:** align endpoints with actual backend spec; update openapi script URL ([61b049d](https://github.com/Pantrist-dev/pantrist-ha-integration/commit/61b049d4ccebdd7e025acbd5b54dea7a662308e3))
* **integration:** pre-import OAuth client + use display in dashboard card ([40fa475](https://github.com/Pantrist-dev/pantrist-ha-integration/commit/40fa475373c2aac848f7fb84909c47f8a2b02fb0))
* **manifest:** drop httpx + attrs from requirements — HA Core bundles both ([a4a7be2](https://github.com/Pantrist-dev/pantrist-ha-integration/commit/a4a7be263897678d2a75e6f16400f4b3fae8e583))
* **oauth:** consent page URL is www.pantrist.app, not app.pantrist.app ([a82384e](https://github.com/Pantrist-dev/pantrist-ha-integration/commit/a82384eea877ae3ce51c45aa04c2d97d8e6d45d7))


### Refactoring

* **api:** use typed DTO parsing now that generator is patched ([6d051f2](https://github.com/Pantrist-dev/pantrist-ha-integration/commit/6d051f2f363cbae26a5ee2dd67f2445e6d6d63a0))
* **coordinator:** drop the 5-min poll, refresh on socket reconnect ([19632d8](https://github.com/Pantrist-dev/pantrist-ha-integration/commit/19632d841d7a8e6a1fa6e53258d1095825f80084))
* replace Docker Add-on with Custom Integration ([8ff6d68](https://github.com/Pantrist-dev/pantrist-ha-integration/commit/8ff6d688643f25d6374afd8438f6f3830df381b0))


### Documentation

* capture multi-list, todo, blueprints, removal + mypy workflow ([3e7e348](https://github.com/Pantrist-dev/pantrist-ha-integration/commit/3e7e348e6e6792e91835c9598f4ca8e45e7ff528))
* cover binary sensors, calendar, next-expiration, reconfigure, ([290f1fa](https://github.com/Pantrist-dev/pantrist-ha-integration/commit/290f1fa43913ec3a989fd7f6253278e11388dc13))
* explicit 'add the To-do list card' walkthrough ([67c8296](https://github.com/Pantrist-dev/pantrist-ha-integration/commit/67c82965d856b2e7817d36f260f2d02ec8306e64))
* **ha-addon:** rewrite for OAuth flow ([bde4319](https://github.com/Pantrist-dev/pantrist-ha-integration/commit/bde4319d1a9d3d2cc25077c732a711a5fa51a7d5))
* switch documentation to English ([4fe8986](https://github.com/Pantrist-dev/pantrist-ha-integration/commit/4fe898673f2ffd2fbc43561410e4c42ea7200d89))
