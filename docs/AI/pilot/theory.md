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
This is the known result for control variates and PPI++ (Angelopoulos et al. 2023). For yes/no judges, no
unbiased method does better (Dorner et al. 2025, Theorem 5). For other scores this isn't proved: 1 / (1 − ρ²)
is then what PPI++ reaches with this score, not a limit for every method.

**Twice the data therefore means R² = 1/2.**

## 2. Twice the data needs 82.8% agreement

Suppose the judge says yes or no and agrees with people on a share a of the pairs.

**Claim.** If ½ ≤ a < 2(√2 − 1) ≈ 0.828, then τ < 2, whatever the win rate is. (Below ½ a judge can be
turned around: one that is nearly always wrong is as useful as one that is nearly always right.)

*Proof.* Fix b and the share of mistakes e = 1 − a. Let x be the missed wins, so e − x are the false
wins. The judge says "win" on a share p = b + e − 2x of the pairs, and the covariance (for 0/1 votes) is
c = b − x − bp. Both are straight lines in x. ρ² = c² / (b(1 − b) p(1 − p)). A squared straight line
divided by a positive concave function is convex, so its maximum lies at an end: all mistakes are
missed wins, or all are false wins.

If all are missed wins, ρ² = (1 − b)(b − e) / (b(1 − b + e)). Setting this to 1/2 gives
a = 1 − b + b / (2 − b). This is smallest at b = 2 − √2, where a = 2(√2 − 1). The other end is the same
case with b and 1 − b swapped. The ends exist if e ≤ min(b, 1 − b).

If not, swap wins and losses if necessary so that b ≥ ½. Then 1 − b < e ≤ ½ ≤ b. One end is still x = e, and
there ρ² < (2b − 1) / (2b) < ½. At the other end every loss is called a win, so x = e − (1 − b) and
ρ² = (1 − b)(b + e − 1) / (b(2 − b − e)). This grows with e, and at e = ½ it is below ½ for every b. □

82.8% is the best case, for a chatbot that wins 41% or 59% of its pairs. All others need more. On our data
the best judge agrees on 78.8% of all pairs. For each of the 16 chatbots, we compared the best judge for this
chatbot with the agreement needed at its win rate. It is always too low. The closest are Claude-v1 (82.9%,
needed 85.7%) and GPT-3.5 (81.2%, needed 84.3%). So no single judge could have doubled the data for any
chatbot.

## 3. When Dorner et al.'s bound applies

Their Theorem 6 says ρ² ≤ 1/2 if ½ ≤ a ≤ b: the judge agrees with people less often than the chatbot wins.
With the best judge for each chatbot, this holds for 1 of our 16 chatbots, GPT-4. For the others we need
Section 2. For committees their Theorem 10 gives a similar bound for scores, with a condition on the
score's "soft accuracy", which we did not check. So for a committee, "below 2" is a finding here and not a
consequence of a theorem.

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

## 6. A person as the judge

Three shares that papers often print are enough to compute τ of any yes/no judge, also of a person: how
often the two agree (A), and how often the chatbot wins according to each of them (b₁, b₂). With
mᵢ = 2bᵢ − 1,

ρ = (2A − 1 − m₁m₂) / √((1 − m₁²)(1 − m₂²)).

Chiang et al. (2024) let two experts vote again on Chatbot Arena pairs of GPT-4-Turbo, 160 against GPT-3.5
and 160 against Llama-2-13b. From their two tables:

| Judge of the crowd's votes | against GPT-3.5 | against Llama-2-13b |
|---|---|---|
| Expert 1 | 1.04 | 1.01 |
| Expert 2 | 1.29 | 1.03 |
| GPT-4 | 1.10 | 1.06 |

So on these pairs **an expert as the judge would not have doubled the data either**. Each value is uncertain
(the widest 95% interval is 1.10 to 1.64), and the pairs are special, because GPT-4-Turbo wins about 80% of
them. They can't be compared directly with our 1.27 and 1.39, which come from other pairs.

*A mistake we made here.* The first version assumed that half of the answers win and got 1.26 to 1.78 for the
experts. The same paper shows that this is wrong for these pairs. A separate checker found it.

## 7. More votes per pair

If the truth of a pair is the average of h votes, its variance is Var(y)(C + (1 − C)/h). The judges
explain the same amount as before, so R² is divided by C + (1 − C)/h. The rest grows because less of it
is noise. This is one reason why MT-Bench, where the truth is a majority of experts, gives larger
savings than single votes.

## 8. If the judges choose the pairs: τ is at most squared

> **Corrected on 25 Dec 2026,** after a separate check. The proof was right, but we had used the claim too widely. It needs two things that the first version did not say clearly:
> (1) τ must belong to the *best possible* use of the judges' votes, and (2) there must be endlessly many pairs. The changes are marked with "Corrected".

*Example.* A teacher may look at 100 of 1,000 exams that a machine has graded. Drawing them by chance wastes time on exams where the machine is surely right. It is better
to look more often where the machine is unsure, and to count these exams less, so that the average stays fair. How much can this help?

Let p be the chance that a person says yes on a pair, as far as the judges' votes can tell, b the average of p (the win rate), and y the vote (0 or 1). Choose each
pair with a rate u that may depend on the judges' votes. The fair estimate is the average of a score f over all pairs, plus the corrected mistakes of f on the chosen pairs.
With endless pairs its variance is E[u] · E[(y − f)² / u] / n (Zrnic & Candès 2024).

**The best choice.** By Cauchy–Schwarz, E[u] · E[(y − f)² / u] ≥ (E[e])², where e² = E[(y − f)² | judges] is at least p(1 − p). Both are equal for f = p and
u = e = √(p(1 − p)). So the largest saving with a choice is

τ_choice = b(1 − b) / (E[√(p(1 − p))])². With pairs drawn by chance it is τ = b(1 − b) / E[p(1 − p)].

**Claim.** If f = p, the best possible score, then τ ≤ τ_choice ≤ τ² / (4b(1 − b)). For a chatbot that wins half of its pairs: **τ ≤ τ_choice ≤ τ².**

*Corrected: when may we use it?* For one yes/no judge every fair score is as good as p, so the claim is exact. For a committee we only know the τ of a learned score, such as ridge. That score is
a bit worse than p, so its τ is a bit too small, and its square can lie below what a choice really reaches. For our committee the number is a rough guide, not a proof.
And with a fixed pile, like the 1,000 exams above, one can look at *all* doubtful exams. Then the error can become zero, and no limit in terms of τ exists.

*Proof.* Left: (E[e])² ≤ E[e²]. Right: p(1 − p) ≤ ¼, so e ≤ ½ and e² ≤ e / 2. Therefore E[e] ≥ 2E[e²] = 2b(1 − b) / τ, and
τ_choice ≤ b(1 − b) · τ² / (4b²(1 − b)²) = τ² / (4b(1 − b)). □

- **When is the right side reached?** Only if e is 0 or ½ on every pair: the judges either know the answer for sure or know nothing at all. Real judges are in between.
- **When does choosing help nothing?** If e is the same on every pair. A yes/no judge that is right equally often when it says yes and when it says no is such a case (p = 0.2 or
  0.8, for example). It cannot tell us where it is unsure. A committee can: it is unsure where its members disagree. *Corrected:* most yes/no judges are not exactly like this,
  so even one of them can gain a little (on our data less than 1% on average).
- **Twice the data.** By chance we need τ = 2, so R² = ½. With a choice, b = ½ and ideal judges, τ = √2 ≈ 1.41 would be enough, so R² ≈ 0.29.

The formula for the best choice is known. We did not find the claim in the papers that we read, but we did not search for long, and it is a short step from the known formula.

## What these proofs don't say

- Sections 2 and 3 are about yes/no judges. A committee gives a score, which can be worth more than its
  yes/no version.
- Section 4 needs equal judges. Ours are not equal, so we use it for the "What if" page only.
- Section 5 needs the agreement of two people, which our dataset doesn't contain. It also assumes that voters
  are interchangeable, but in the Arena the voter is the person who asked the question.
