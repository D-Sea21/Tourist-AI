# Model selection recommendation — Task 06.1

## Recommendation

Keep Content-Based as the selected warm-start model because it was the strongest overall model on validation under the agreed Task 06 Protocol B. Do not replace it with Popularity because Popularity led the one test partition; that result is descriptive and test was not used for selection. Keep train-count popularity as a baseline and fallback for users with no interaction history. Retain the hybrid as an additional candidate, but the validation-only component ablation indicates content+popularity deserves a separately registered follow-up experiment.

Use Protocol B for “recommend items not previously exposed.” Use Protocol A for “recommend items without prior positive feedback” where repeat exposure is allowed. Report both definitions when the product question is not fixed; they exclude different target events.

## Evidence

- Protocol B validation NDCG@10: Content 0.0927; selected hybrid 0.0887; count Popularity 0.0672.
- Protocol B test NDCG@10: Content 0.0620; hybrid 0.0792; count Popularity 0.0856. Test comparison does not alter model choice.
- New-user simulation: at zero history profile-assisted Content was 0.1285 NDCG@10; label this generation-input-assisted.
- New-item simulation: Content recommended 352 held-out items at K=10; CF recommended none by design.

Before product claims, repeat with a larger item catalog, multiple synthetic seeds and real or independently collected preference judgments. Do not use generated user profiles as independent ground truth.
