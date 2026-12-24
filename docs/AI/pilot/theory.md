# The maths behind the results

Short proofs, from the simplest idea to the ones that explain why the committee stops where it stops.
Every formula is also checked by brute force in `tests/test_theory.py`.

**Notation.** One chatbot is graded. For each of its pairs, y = +1 if the person prefers it and −1 if
not. b is its win rate, the share of pairs with y = +1. f is anything the judges say about the pair:
one vote, an average, a weighted sum. ρ is the correlation of y and f over the chatbot's pairs.

## 1. What a judge is worth: τ = 1 / (1 − ρ²)

*Example.* 100 people vote. The judge votes on the same 100 pairs and on thousands more. On the 100
pairs the judge says 60% wins, on all pairs 55%. So these 100 pairs were a bit lucky, and we correct
the human average downwards.

The estimate is ȳ − λ (f̄ on the n labelled pairs − f̄ on all pairs). With endless unlabelled pairs, its
variance is Var(y − λf) / n. The best λ is Cov(y, f) / Var(f), and it leaves Var(y)(1 − ρ²) / n. People
alone have Var(y) / n. The ratio is τ = 1 / (1 − ρ²). For weights learned on other data nothing
changes: f is then one more fixed score. With the best possible weights, ρ² is the R² of a regression.
This is the known result for control variates and PPI++ (Angelopoulos et al. 2023; Dorner et al. 2025,
Theorem 5, show that no unbiased method does better).

**Twice the data therefore means R² = 1/2.**

## 2. Twice the data needs 82.8% agreement

Suppose the judge says yes or no and agrees with people on a share a of the pairs.

**Claim.** If a < 2(√2 − 1) ≈ 0.828, then τ < 2, whatever the win rate is.

*Proof.* Fix b and the share of mistakes e = 1 − a. Let x be the missed wins, so e − x are the false
wins. The judge says "win" on a share p = b + e − 2x of the pairs, and the covariance (for 0/1 votes) is
c = b − x − bp. Both are straight lines in x. ρ² = c² / (b(1 − b) p(1 − p)). A squared straight line
divided by a positive concave function is convex, so its maximum lies at an end: all mistakes are
missed wins, or all are false wins.

If all are missed wins, ρ² = (1 − b)(b − e) / (b(1 − b + e)). Setting this to 1/2 gives
a = 1 − b + b / (2 − b). This is smallest at b = 2 − √2, where a = 2(√2 − 1). The other end is the same
case with b and 1 − b swapped. The ends exist if e ≤ min(b, 1 − b). If not, a ≤ max(b, 1 − b), and
then τ ≤ 2 by Dorner et al. (2025), Theorem 6. □

On our data the best judge agrees on 78.8% of all pairs, and on at most 85.2% for a single chatbot
(GPT-4, where 89.8% would be needed). So no single judge could have reached twice the data.

## 3. When Dorner et al.'s bound applies

Their theorem says ρ² ≤ 1/2 if ½ ≤ a ≤ b: the judge agrees with people less often than the chatbot
wins. With the best judge for each chatbot, this holds for 1 of our 16 chatbots, GPT-4. For the others
the theorem is silent, and "below 2" is a finding, not a consequence of the theorem.

## 4. Equally good and equally alike judges

*Example.* Ten judges who copy each other are one judge.

Let k judges have the same correlation ρ with people and the same correlation r with each other. By
symmetry, the best weights are equal. The sum S of the k votes (scaled to variance 1) has
Cov(y, S) = kρ and Var(S) = k + k(k − 1)r. So

R²(k) = kρ² / (1 + (k − 1)r), which grows only up to ρ² / r.

k / (1 + (k − 1)r) is the "number of independent judges" that the committee is worth. On our data the
errors of the 32 judges are worth 1.8 independent ones.

## 5. The ceiling: people disagree with each other

*Example.* On half of the pairs people are split 50:50. Nobody can predict those votes.

Let g be the average vote of all people on a pair. Two different people vote y and y′. Given the pair
they are independent, so E[y y′] = E[g²]. Nobody can explain more than Var(g), and
Var(g) / Var(y) = Corr(y, y′). If two people agree on a share A of the pairs, E[y y′] = 2A − 1. So

C = largest possible R² = (2A − 1 − m²) / (1 − m²), with m = 2b − 1. For b = ½ this is 2A − 1.

With A = 75%, C = ½: even a perfect judge then only doubles the data. The same idea is in Chaganty,
Mussmann & Liang (2018) for scores instead of votes.

## 6. A second person as the judge

If the "judge" is another person from the same crowd, ρ = C and τ = 1 / (1 − C²). In a check of Chatbot
Arena votes, two experts agreed with the crowd on 72.8, 73.8, 77.8 and 83.1% of the pairs (Chiang et al.
2024). If half of the answers win, that makes such an expert worth τ = 1.26 to 1.78. The best single
judge is at 1.27, all 32 judges at 1.39.

This is the fairest comparison we have: **an expert as the judge would not double the data either.** It
uses published agreement on other pairs, because our data has one vote per pair.

## 7. More votes per pair

If the truth of a pair is the average of h votes, its variance is Var(y)(C + (1 − C)/h). The judges
explain the same amount as before, so R² is divided by C + (1 − C)/h. The rest grows because less of it
is noise. This is one reason why MT-Bench, where the truth is a majority of experts, gives larger
savings than single votes.

## What these proofs don't say

- Sections 2 and 3 are about yes/no judges. A committee gives a score, which can be worth more than its
  yes/no version.
- Section 4 needs equal judges. Ours are not equal, so we use it for the "What if" page only.
- Sections 5 and 6 need A, which our dataset doesn't contain.
