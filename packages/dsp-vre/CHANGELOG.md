# Changelog

## [0.5.0](https://github.com/dasch-swiss/dsp-tools/compare/dsp-vre-v0.4.0...dsp-vre-v0.5.0) (2026-12-23)


### ⚠ BREAKING CHANGES

* **dsp-vre:** remove the check for a public file in a private project (DEV-8634) ([#2578](https://github.com/dasch-swiss/dsp-tools/issues/2578))

### Enhancements

* **dsp-vre:** require at least one keyword in a project (DEV-8643) ([#2581](https://github.com/dasch-swiss/dsp-tools/issues/2581)) ([f771ca6](https://github.com/dasch-swiss/dsp-tools/commit/f771ca6412a1b08ccfd1d9e79db60b64f109d1b9))
* **migration:** request the admin data in the project export (DEV-8043) ([#2598](https://github.com/dasch-swiss/dsp-tools/issues/2598)) ([4011092](https://github.com/dasch-swiss/dsp-tools/commit/40110921fd2a2d8f04344ebe772aeed63026c26f))


### Bug Fixes

* **dsp-vre:** accept only a Creative Commons license as data license (DEV-8633) ([#2580](https://github.com/dasch-swiss/dsp-tools/issues/2580)) ([d718c1e](https://github.com/dasch-swiss/dsp-tools/commit/d718c1edd7114d0ab04391d43ef80b6c61f41188))
* **dsp-vre:** check the longname with the rule of the server (DEV-8647) ([#2583](https://github.com/dasch-swiss/dsp-tools/issues/2583)) ([445819a](https://github.com/dasch-swiss/dsp-tools/commit/445819a117d8402c368f923f3ff85b5a2c43108d))
* **dsp-vre:** check the shortname with the rule of the server (DEV-8632) ([#2582](https://github.com/dasch-swiss/dsp-tools/issues/2582)) ([b8e5e27](https://github.com/dasch-swiss/dsp-tools/commit/b8e5e27fdffd417cb972d7869412ad2afbe441e3))


### Maintenance

* **dsp-vre:** remove the check for a public file in a private project (DEV-8634) ([#2578](https://github.com/dasch-swiss/dsp-tools/issues/2578)) ([d8e7da1](https://github.com/dasch-swiss/dsp-tools/commit/d8e7da179534cf15619b6432ac74f5312f63210d))


### Documentation

* **dsp-vre:** document the parameters and fields in the reference and add the docs rules ([#2575](https://github.com/dasch-swiss/dsp-tools/issues/2575)) ([e50869c](https://github.com/dasch-swiss/dsp-tools/commit/e50869cefa0eff50adec84f08d9c4320d65e1023))

## [0.4.0](https://github.com/dasch-swiss/dsp-tools/compare/dsp-vre-v0.3.0...dsp-vre-v0.4.0) (2026-12-17)


### ⚠ BREAKING CHANGES

* **dsp-vre:** import the public names from the modules vre_* ([#2566](https://github.com/dasch-swiss/dsp-tools/issues/2566))
* use localhost instead of 0.0.0.0 for the local stack, so that DSP-APP works in Safari ([#2562](https://github.com/dasch-swiss/dsp-tools/issues/2562))
* **dsp-vre:** replace set_up_project with one operation for each kind of item (DEV-8550) ([#2547](https://github.com/dasch-swiss/dsp-tools/issues/2547))
* **dsp-vre:** add a membership only for a user with the same username and email (DEV-8544) ([#2545](https://github.com/dasch-swiss/dsp-tools/issues/2545))
* **dsp-vre:** write a project, users and memberships to the server (DEV-7975) ([#2534](https://github.com/dasch-swiss/dsp-tools/issues/2534))

### Enhancements

* **dsp-vre:** add a membership only for a user with the same username and email (DEV-8544) ([#2545](https://github.com/dasch-swiss/dsp-tools/issues/2545)) ([3deb9f4](https://github.com/dasch-swiss/dsp-tools/commit/3deb9f4cdef312480efb511a6a39e8d89f22a1f2))
* **dsp-vre:** add the create interface and implement its dataclasses (DEV-7975) ([#2525](https://github.com/dasch-swiss/dsp-tools/issues/2525)) ([35c4726](https://github.com/dasch-swiss/dsp-tools/commit/35c4726c4b9fde2f853f1fc8bff0a43053a0dd2e))
* **dsp-vre:** replace set_up_project with one operation for each kind of item (DEV-8550) ([#2547](https://github.com/dasch-swiss/dsp-tools/issues/2547)) ([c0d5037](https://github.com/dasch-swiss/dsp-tools/commit/c0d50371c74a305193e0e1f7699904f2dc428744))
* **dsp-vre:** write a project, users and memberships to the server (DEV-7975) ([#2534](https://github.com/dasch-swiss/dsp-tools/issues/2534)) ([c03cfec](https://github.com/dasch-swiss/dsp-tools/commit/c03cfec27eff6565540f39e2ae88e7afe5424eb1))
* show the error ID, code and message when the ingest service rejects a file (DEV-8114) ([#2554](https://github.com/dasch-swiss/dsp-tools/issues/2554)) ([0f2bd8b](https://github.com/dasch-swiss/dsp-tools/commit/0f2bd8b42637c25408a45b7ab781d455868528bd))


### Bug Fixes

* use localhost instead of 0.0.0.0 for the local stack, so that DSP-APP works in Safari ([#2562](https://github.com/dasch-swiss/dsp-tools/issues/2562)) ([8a382e7](https://github.com/dasch-swiss/dsp-tools/commit/8a382e7136082f92806e7d09c3758930768d8850))


### Maintenance

* **dsp-vre:** copy the server code of dsp-tools create (DEV-7975) ([#2532](https://github.com/dasch-swiss/dsp-tools/issues/2532)) ([b9bcb54](https://github.com/dasch-swiss/dsp-tools/commit/b9bcb54ed522c88af59112f73e5a6997d06970f0))
* **dsp-vre:** enforce the import boundary of _create and the docstrings ([#2551](https://github.com/dasch-swiss/dsp-tools/issues/2551)) ([469e3cf](https://github.com/dasch-swiss/dsp-tools/commit/469e3cffcc9a17d18fad7277a2bbbb1e50949b36))
* **dsp-vre:** import the public names from the modules vre_* ([#2566](https://github.com/dasch-swiss/dsp-tools/issues/2566)) ([5357c39](https://github.com/dasch-swiss/dsp-tools/commit/5357c3921bbaf41b581dd6b201f3c976003570bd))
* **dsp-vre:** report progress from the copied create code (DEV-7975) ([#2533](https://github.com/dasch-swiss/dsp-tools/issues/2533)) ([f206b31](https://github.com/dasch-swiss/dsp-tools/commit/f206b312fc2f50bba2db233b88aea7b17526c846))


### Documentation

* **dsp-vre:** add CONVENTIONS.md and REVIEW.md ([#2550](https://github.com/dasch-swiss/dsp-tools/issues/2550)) ([85c2cd9](https://github.com/dasch-swiss/dsp-tools/commit/85c2cd9b4a9e4ce0be6ad41c436b9dd5e59ac658))
* **dsp-vre:** add import paths addendum to ADR 0001 ([#2565](https://github.com/dasch-swiss/dsp-tools/issues/2565)) ([6739b4f](https://github.com/dasch-swiss/dsp-tools/commit/6739b4f2b6d31952cdd72453ed6e2d20bd8e4222))
* **dsp-vre:** add user guide and create pipeline diagrams (DEV-7975) ([#2542](https://github.com/dasch-swiss/dsp-tools/issues/2542)) ([8abf522](https://github.com/dasch-swiss/dsp-tools/commit/8abf5229cdd6c99b7203d88d5bf69f0324ee5f4e))
* **dsp-vre:** check the workflow example with ruff and mypy ([#2546](https://github.com/dasch-swiss/dsp-tools/issues/2546)) ([6ff1ca1](https://github.com/dasch-swiss/dsp-tools/commit/6ff1ca1d2b2b97404674a086a91e458be9ac6429))
* split CONTEXT.md into one glossary per package ([#2549](https://github.com/dasch-swiss/dsp-tools/issues/2549)) ([629e3bf](https://github.com/dasch-swiss/dsp-tools/commit/629e3bf540cc44ed27cb698e4115355f77046324))

## [0.3.0](https://github.com/dasch-swiss/dsp-tools/compare/dsp-vre-v0.2.0...dsp-vre-v0.3.0) (2026-12-09)


### ⚠ BREAKING CHANGES

* make the ontology comment mandatory (RDU-209) ([#2538](https://github.com/dasch-swiss/dsp-tools/issues/2538))

### Enhancements

* make the ontology comment mandatory (RDU-209) ([#2538](https://github.com/dasch-swiss/dsp-tools/issues/2538)) ([a0edc38](https://github.com/dasch-swiss/dsp-tools/commit/a0edc38e3a9579f09a700fdd8d84bb912def5feb))

## [0.2.0](https://github.com/dasch-swiss/dsp-tools/compare/dsp-vre-v0.1.0...dsp-vre-v0.2.0) (2026-12-02)


### ⚠ BREAKING CHANGES

* **ingest-xmlupload:** send the project as one bulk data import (DEV-8033) ([#2513](https://github.com/dasch-swiss/dsp-tools/issues/2513))

### Enhancements

* **ingest-xmlupload:** send the project as one bulk data import (DEV-8033) ([#2513](https://github.com/dasch-swiss/dsp-tools/issues/2513)) ([e404b91](https://github.com/dasch-swiss/dsp-tools/commit/e404b91a575854dc662c527775a05645962dd7f3))

## 0.1.0 (2026-11-25)


### Enhancements

* **dsp-vre:** add a client for the v3 bulk data import (DEV-8032) ([#2510](https://github.com/dasch-swiss/dsp-tools/issues/2510)) ([7142946](https://github.com/dasch-swiss/dsp-tools/commit/7142946cf9199fceb310efaed54744e0b05802fb))
* reach ingest under /ingest on the API host (DEV-8060) ([#2472](https://github.com/dasch-swiss/dsp-tools/issues/2472)) ([591e4ef](https://github.com/dasch-swiss/dsp-tools/commit/591e4ef25731c4165cd9930206a02d8632d34a74))


### Maintenance

* **dsp-vre:** move the HTTP clients into dsp-vre (DEV-7976) ([#2509](https://github.com/dasch-swiss/dsp-tools/issues/2509)) ([077bb13](https://github.com/dasch-swiss/dsp-tools/commit/077bb1330369db301b5e4a9544fc1cdd2fbda3af))
