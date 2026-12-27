# V7.4e portrait detail scroll regression

Date: 2026-12-27

The latest portrait-core browser run failed at `ci_shards.py` after the test explicitly set `#detailPanel` to a bounded 240px scroll viewport and retained the nonzero-scroll assertion.

Root cause confirmed from the private V7.4e patch source:
- The portrait rule for `body.mobile-detail-open #detailPanel:not([hidden])` declared `height:auto!important` and `max-height:none!important`.
- The test applies ordinary inline `height` and `max-height` values. The stylesheet's `!important` declarations therefore override the test's bounded viewport, preventing the test from reliably creating the intended scroll container.
- The assertion `assert previous > 0` remains unchanged. No test condition was removed or weakened.

Private patch commit: `fa750628769d8ed6ad76fce1b6556e0eeeeb7e70`

Correction:
- Keep the portrait detail panel as a flex column with `min-height:0`, `overflow-y:auto`, momentum scrolling and overscroll containment.
- Remove `!important` only from the portrait rule's `height:auto` and `max-height:none`, allowing a bounded inline test viewport while preserving normal flex sizing.
- Restore scroll after confirmation on two animation frames and snapshot the detail scroll position before form-control focus, restoring after iOS keyboard dismissal.
- Add a static build gate to prevent the conflicting sizing declarations from returning.

This note records the source-level diagnosis and patch only. Build, idempotence, generated HTML integrity, browser results, CJK/Raw-ID scans, and device QA must be established by the subsequent workflow run and owner testing.


## Follow-up static-gate correction

The first post-fix workflow attempt reached the new source gate but stopped because the CSS rule selector included leading indentation and the gate used an untrimmed `startsWith` check. The runtime CSS correction was not implicated. The private patch gate now trims each CSS line before matching; this follow-up changes no generated CSS behavior. The next workflow run must still execute against the latest private implementation SHA and establish the full browser result.

Private gate-only commit: `0bfd023425000799edda8bb624920c575756344c`.


## Follow-up confirmation-state race

Run #131 used private source SHA `0bfd023425000799edda8bb624920c575756344c`. The portrait detail panel passed the nonzero `scrollTop` assertion, then the core shard exposed a separate confirm-label race: the document-level click listener scheduled `syncAction()` after the confirm handler and replaced the green check with the pending label. The scroll assertion remains unchanged.

Private fix commit: `7777e916df91c8ff2a2436ca9f6769eba9279a61`. The action row now preserves a green confirmed state for two seconds and resets it after the interval or when clearing the file. The next full run must validate this exact source SHA.


## Follow-up scroll-retention timer guard

Run #132 used private source SHA `7777e916df91c8ff2a2436ca9f6769eba9279a61`. The portrait-core shard passed the nonzero scroll assertion and the green confirmation-label check, then failed exact `scrollTop` equality after confirmation. The focusout handler was scheduling delayed restoration timers even in desktop browser sessions where `body.kb-open` was false; a stale timer could overwrite the test's later intentional scroll position.

Private fix commit: `e8350b6e7d186ebb9a4ce42a4a7526d3c924365b`. Delayed focusout restoration is now conditional on the iOS keyboard-open state. The scroll assertion remains unchanged; the next run must verify desktop confirm retention and preserve the iOS keyboard-dismissal path.


## Follow-up focusout timer lifecycle

Run #133 again passed the scroll-container and green-confirm-label checks, but failed the exact post-confirm `scrollTop` equality assertion. The keyboard-only focusout guard alone did not prevent the stale restoration timer from changing the panel position.

Private fix commit: `dd7add769c26ecc49dbb2c32e507d9c3f015204a`. Focusout restoration timers are now tracked and cancelled on a new input focus, confirmation, and clear-file. The 180/320ms restoration remains available only while `body.kb-open` is active. The public test adds safe numeric/CSS diagnostics if equality still fails, while retaining the exact assertion.


## Confirmed scroll owner and pending-snapshot fix

Run #135 diagnostic showed `#detailPanel` itself is the scroll container (`overflowY:auto`, `scrollHeight=1374`, `clientHeight=651`); `.editor-fields` remained `overflowY:visible`. The nonzero-scroll assertion failed because a pending focusout restoration timer could restore the earlier focus-entry snapshot after a later intentional scroll.

Private fix commit: `c0dff4d5767440ae032a480ebe61b474685928f2`. The pending keyboard-dismissal snapshot now tracks subsequent detail-panel scroll events, so the delayed restore uses the latest intended position. The 180/320ms restore remains gated by `body.kb-open`; timers are cancelled on refocus, confirm and clear-file. The scroll assertions remain unchanged.


## Follow-up action-row focusout exclusion

Run #137's post-confirm diagnostic showed `previous=722`, `scrollTop=0`, `scrollHeight=1373`, `clientHeight=651`, `overflowY=auto`, `bodyKbOpen=false`, and active element `#v74e-confirm`. The panel was scrollable; focus transition to the fixed action row was still allowing a stale focusout snapshot to reset it.

Private fix commit: `12ff8bca103503f2ac3ccf901a38a119d838105c`. Focusout events whose related target is inside `#v74e-action-row` now cancel pending restoration, clear the old focus-entry snapshot, and return. The confirm handler also clears that snapshot before capturing the current scrollTop. Assertions remain unchanged.


## Follow-up pointerdown capture before action-row focusout

Run #138 still showed `previous=722` and `scrollTop=0` after confirm, with `bodyKbOpen=false` and active element `#v74e-confirm`. The relatedTarget-only exclusion was insufficient because focusout can occur before the target is reliably available during pointer activation.

Private fix commit: `32b0a942a84e809b6a8a5fa57ce84bf647274524`. A capture-phase pointerdown listener on `#v74e-action-row` now sets `suppressActionFocusout`, cancels pending restore timers and clears the old focus snapshot before focus moves. The focusout handler returns while suppression is active; the row click then releases it. The scroll assertions remain unchanged.


## Follow-up static gate correction

Run #139 stopped before browser execution with `PATCH_SOURCE_LINE_0:SystemExit` after a brittle static gate searched generated output for the literal `row.addEventListener('pointerdown'` string. The runtime pointerdown suppression code itself remains in the private patch.

Private correction commit: `9124eecdcb1476def3b1dd57a524eb5a4834b168`. Only the brittle output-text gate was removed; runtime focusout suppression and all original scroll assertions remain. The next run must establish static-build first, then browser behavior.


## Follow-up focusout static-gate token synchronization

Run #140 failed static-build before HTML generation because the existing scroll-preservation gate still expected the old relatedTarget-only focusout condition after runtime had been changed to `suppressActionFocusout || relatedTarget`.

Private correction commit: `d364e92e72d195b124cc11d31b2ed2fecbe447bc`. The static gate now matches the new runtime condition. No runtime behavior or test assertion was changed by this correction.


## Follow-up baseline focusout viewport synchronization

Run #141 still showed `previous=722` and `scrollTop=0` after confirm despite action-row pointerdown suppression. Direct baseline inspection found its original document-level focusout listener schedules a 160ms callback that invokes `syncKeyboardState()`, independently of the V7.4e focusout timers. That viewport reflow can occur after the confirm click and reset the detail panel's position.

Private fix commit: `546519b0aabe2d53a0d5c370ed5a4413185db02a`. The V7.4e wrapper now snapshots detailPanel.scrollTop around the original syncKeyboardState call and restores it across two animation frames after the viewport/body keyboard state update. Original function behavior is retained; assertions remain unchanged.


## Follow-up stale baseline focusin callback

Run #142 still showed the panel scroll reset after confirm. Baseline source inspection found a separate 180ms focusin callback that calls `event.target.scrollIntoView()` and `scrollFocusedInputAboveKeyboard()` after checking only `isConnected`; it can therefore run after the captured input has already blurred.

Private fix commit: `8794a762a928484db1f72f661feb5ad86885f3e2`. The delayed callback now returns unless `document.activeElement === event.target`, preventing stale scroll of a blurred field. A static gate checks the guard; all scroll assertions remain unchanged.
