# Playtest 1

60 Haiku player bots played the game with 20 personalities, and 20 of them, drawn at random, reviewed it. 15 Sonnet
bots then tried to disprove what the players reported. The confirmed bugs were fixed, three improvements were built from
the reviews, and the same 20 personalities reviewed the new version.

The bots did not do the actuarial work. They used stand-in commands ("finish this mission", "make a mistake") in place of
an Excel file or a script, so the scores are about the screens, the messages and the office page. They say nothing
about whether the exercises teach well. The reviewers are AI bots, so read their scores as a guide to which screens to look at first.

## What ran

| | |
|---|---|
| Haiku players | 60 of 60 reported back; 20 of 20 reviews returned |
| Sonnet checkers | 15: one merged the reports, 14 tried to disprove them |
| Findings, first round | 86: 27 confirmed, 29 are how the game is designed, 20 matters of taste, 10 disproved |
| Second round | the same 20 personalities on the new version, 5 Sonnet checkers: 9 more findings confirmed |
| Scripted players | 344 games on the old version, about 150 on the new one |
| Damaged learner files | 528 broken workbooks and scripts submitted to the new checkers |
| Real checkers, model answers | all 40 problems cleared, in all four departments, to the passport stamp |

## Scores before and after

Average of 20 reviews, each out of 10.

| | Clarity | Readability | Look | Feedback | Control |
|---|---|---|---|---|---|
| Before | 5.15 | 4.25 | 7.10 | 6.20 | 4.90 |
| After | 6.15 | 5.25 | 7.25 | 6.60 | 6.25 |
| Raised / lowered it | 14 / 0 | 12 / 0 | 7 / 4 | 9 / 3 | 17 / 1 |

Clarity: do I know what to do next? Readability: how easy the text is to take in. Look: the office page and comics.
Feedback: does the game tell me how I did and why? Control: can I recover, go back and choose?

Readability is still the lowest score. The remaining complaints are about long hints and trade words.

## The 20 reviews

"Before" is the bot's own review of the old version. "After" is the same personality on the new version.

### Mei, cosy-game fan (p00)

| | Clarity | Readability | Look | Feedback | Control | Total /50 |
|---|---|---|---|---|---|---|
| Before | 4 | 3 | 7 | 6 | 5 | 25 |
| After | 5 | 3 | 8 | 6 | 6 | 28 |

**Before: Cosy office, but the first ten minutes asked me to decode codes I was never taught.** I liked the building. The lift, Priya's office in the corner and the comic faces made it feel like somewhere I'd want to decorate, and the +10 XP ticks felt good. But mission A1.1 dropped WP_2019 and EE_ and UPR on me with no meaning, and the hints assumed I knew them already. The hint talking about a CFO question I hadn't seen yet confused me more. On the phone the floor labels are too small to read. I would keep going for the building and the comics, but I'd put the glossary and the decorating in before the spreadsheet maths.

*Would change first:* Add a one-line glossary the first time each code appears (WP = written premium, EP = earned premium, UPR = unearned premium) and make the hints match the order the player sees things in.

**After: Cosy office, puzzling words, nice little comics.** I like the office page a lot. My desk glows when it is my turn, the comics with Priya and Tom are sweet, and I liked moving through the floors. The Next bar at the top is the best thing in the game: I always knew what to type. But the words start to pile up. Hints open with a block of code and Excel steps, the words list is about fifty terms long, and the switch in A2 asks me to set something it never explains. The scorecard says Solid and habits with no key, and I felt quietly anxious that my desk was meant to stay clean. I would keep going for the characters, but I would read the hints with a cup of tea in hand and some dread.

*Would change first:* Break hints into one step at a time with a Next button, and put a one-line meaning beside each word the first time it appears in a mission.

### Viktor, speedrunner (p01)

| | Clarity | Readability | Look | Feedback | Control | Total /50 |
|---|---|---|---|---|---|---|
| Before | 6 | 3 | 7 | 6 | 5 | 27 |
| After | 7 | 5 | 6 | 7 | 7 | 32 |

**Before: Pretty office, too much text, and a pass that does not say what it means.** I got through Core in about ten commands, and the office page is the best part: the building, the desk and the comics make it feel like a place. But I do not read. Every play, status and work command dumps the whole header, the full brief and the to-fix list again, and I had to scroll past the same Priya and Tom quotes over and over. The review says PASSED and then says every problem is not yet rated, so I do not know if I am signed off. The next-step lines help. The rest of the text does not earn its space, and I would keep playing only because the rank bar is quick to fill.

*Would change first:* Make play, status and work print only what changed plus one 'Next:' line; move the full brief behind a single 'brief' command.

**After: Fast enough, but it tells me the same thing three times.** Core went fast once I stopped reading. The NEXT banner told me what to do and the review passed without fuss. What annoyed me: the office page says 'run python play.py review' three times on one screen (banner, inbox, comic), and the page is 2600 pixels tall with a big empty patch on the left. Habits, stamps and Stated it/Linked/No flags are never explained where I look. I'd keep going because the unlock is clear and the comics are short, but I'd cut the repeats first.

*Would change first:* Show the next step once on the office page and delete the repeated 'run review' lines from the inbox and comic.

### Priyanka, exam-tired actuarial student (p06)

| | Clarity | Readability | Look | Feedback | Control | Total /50 |
|---|---|---|---|---|---|---|
| Before | 6 | 4 | 8 | 7 | 5 | 30 |
| After | 6 | 4 | 7 | 8 | 6 | 31 |

**Before: Adds up, looks nice, but too much to scroll for a ten-minute break.** Okay, I like that I type play and XP ticks up in plain numbers. Ten, twenty-five, twenty, fifteen, then the boss, and when I add it up it's right, which I appreciate. The building page looks nice and the floors make sense. But it's a wall of stuff for a break: passport, staff ID, KPI, desk, inbox, comic. Where do I click next? I had to scroll past three panels to find it. TPBI and ex-cat just make me bounce. I'd keep going, mostly for the boss-clear feeling.

*Would change first:* Put one 'Next: do X' line at the very top of the office page and in the terminal, above the building, with the single action I should take.

**After: Good rewards, dense page, and one boss that did not tick.** The XP maths is honest and I liked seeing the boss breakdown add up to 100, so I can see what I earned. The promotion felt good. But the office page is a wall of text. I scrolled past the building, the passport and the stickers to find my next job, and the Next bar was the only thing I trusted. After the A2 boss the page still showed the star unticked and 9 missions, which made me wonder whether I had cleared it. I would keep going for one more session, but only because the rewards are quick.

*Would change first:* Make the page show a single 'Do this next' line with the counter, and tick a boss the moment it clears, so the page agrees with the play output.

### Raj, optimiser (p13)

| | Clarity | Readability | Look | Feedback | Control | Total /50 |
|---|---|---|---|---|---|---|
| Before | 6 | 5 | 7 | 6 | 6 | 30 |
| After | 6 | 6 | 8 | 7 | 5 | 32 |

**Before: Clear next steps and a nice building, buried under dense hints and a boss that stalls.** Played Raj's pricing run: A1 to the boss, then a skip to A4. The Still-to-fix lists are the best thing here. Every line names a cell and a hint, and I could do the spreadsheet from them without guessing. The office diagram tells me where I stand. But the boss keeps saying run python play.py card until I type an answer, and the card does not say that Enter leaves the boss open. The page says Title New joiner beside Senior Analyst. The hints are long paragraphs when I just want the formula. I would keep going, but I would read the hints last.

*Would change first:* On the boss screen, show the card choice inline with the exact command (play.py card 1) and say the boss stays open until then.

**After: Cheap XP in a tidy office, but the decision card lets you pick the answer afterwards.** The page is tidy. I like the building with the locked floors and the NEXT banner, which tells me the next step. Pricing Core A1 to A3 came quickly and the promotion messages landed. What annoyed me: the decision card is a free re-roll. I can look at my files, choose the card answer that they already match, and take the full 60 XP with the made-the-call bonus. Nothing stops that. Ten XP bonus for a call I could change at no cost is poor design. I would keep going, because the XP rate is fine, but I would fix the card first.

*Would change first:* Lock the decision card once the checks pass, or make the call before the checks run, so it cannot be changed after the files match it.

### Sven, sandbox player (p15)

| | Clarity | Readability | Look | Feedback | Control | Total /50 |
|---|---|---|---|---|---|---|
| Before | 5 | 4 | 8 | 5 | 6 | 28 |
| After | 6 | 7 | 8 | 6 | 7 | 34 |

**Before: Pretty office, but I got lost in the paperwork.** The building picture is nice, and the comic panels were the first thing I actually looked at. Coming back cold, status and switch told me where I was, which is more than I expected. But the play output is a wall of text: the mission brief, the hint, the still-to-fix list and the inbox all repeat each other. Redo confused me, because my missions number dropped and the XP did not. I skipped three problems to see what happens, and the reward stuff (stickers, passport, rank) felt far away from anything I did. I would keep going for a bit, but I would not come back on purpose without a reason.

*Would change first:* Add a one-line 'where you left off' recap at the top of play, with the last action and what is next, and drop the repeated brief text after the first visit.

**After: Good memory on the page, but the Next line leaves me hunting for the file.** I came back after three skipped problems and the page told me where I was: the building, the missions row and the comic gallery all agree. The "Your last call" card reminded me what I'd committed to on A3, which saved me. But "Do A4.1, Expense block. Save and close your file" doesn't say which file. I had to type mission to find the folder. The office looks busy and friendly. The desk and passport are decoration until something explains what they reward. I would go on, but I'd grumble at the hunt for the file.

*Would change first:* Show the folder and starter file name in the Next banner on the page and in status.

### Kwame, mobile-only player (p17)

| | Clarity | Readability | Look | Feedback | Control | Total /50 |
|---|---|---|---|---|---|---|
| Before | 4 | 4 | 6 | 7 | 3 | 24 |
| After | 6 | 4 | 7 | 7 | 6 | 30 |

**Before: Good comics and XP feedback, but a phone player is pushed into a terminal.** As Kwame on one hand, I liked the comic strips. They read well on the phone and the lines from Priya and Tom made me feel the work mattered. The XP pop-ups and the promotion message were satisfying. What annoyed me: the boss briefs tell me to run python and open brief.md, and I cannot do that on my phone. The building and the pricing floor shrink to thumbnails I cannot read or tap. I kept going because the comics were fun, but on a phone I would stop at the first boss.

*Would change first:* Give the phone a one-column layout with readable floor labels and one plain sentence per boss saying what to do and where to do it.

**After: Good floors, jargon wall in Reinsurance.** Pricing and Claims were fine on a phone: one-line asks, a Next bar that never moves, and a review that tells me what passed. Reinsurance threw me. 'As-if', 'XoL', 'uplift', 'burning cost' and 'occurrence' turn up with no plain gloss where I need them, and the boss titles are questions like 'What is a Loss?' rather than jobs. On the decision card I had to guess what XoL meant, one thumb on the screen. The office building looks good. I would keep going, but I want the words explained where they appear, not hunted for.

*Would change first:* Tap-to-define on every term in mission text and decision cards (XoL, as-if, occurrence, uplift, trend).

### Ingrid, crossword and quiz fan (p18)

| | Clarity | Readability | Look | Feedback | Control | Total /50 |
|---|---|---|---|---|---|---|
| Before | 5 | 6 | 7 | 6 | 6 | 30 |
| After | 5 | 7 | 8 | 6 | 6 | 32 |

**Before: Friendly, honest, a bit cluttered; I know what I did but not what it's for.** The office page is pleasant. The comics help, the desk and staff ID are nice, and the habit checklist reads clearly. Two things annoyed me. First, after my second boss it said I was promoted to Analyst II and then told me to ask for a review before I could move on, so I was never sure if the rank counted. Second, the habits are described well, but nothing says where I should write my judgement call, and I had to guess. On the phone the building is impossible to read. Hints I used sparingly, and I would keep playing for the puzzles, but the page makes me work to know what matters.

*Would change first:* Show next steps on the office page: where to write the judgement call and what the promotion is waiting on, in one line each.

**After: Pretty office, but the stickers and the desk do not agree.** The office page is the best thing here. The floor map with ticks, the mission ladder and the building floors tell me where I am without reading anything. The staff ID and passport look like something I would want to collect. Then the trouble starts: six stickers lit, including No flags and Flawless, while the desk says a selection sits outside the usual range and the header says stamps 0/4. I cannot tell which one to believe. I would keep going, but I would not trust the habits until the numbers agree.

*Would change first:* Make the stickers and the desk flag read from the same source, and have the desk flag name the selection that caused it and the card it conflicts with.

### Jonas, troll (p21)

| | Clarity | Readability | Look | Feedback | Control | Total /50 |
|---|---|---|---|---|---|---|
| Before | 6 | 4 | 8 | 7 | 6 | 31 |
| After | 8 | 7 | 8 | 8 | 7 | 38 |

**Before: Pretty office, wordy missions, and I breezed through the Core.** Finished the whole pricing Core, A1 to A5, without really trying. The stand-ins made the spreadsheet part a click, which is cheating, but the wording got on my nerves: Margaret's memo has a doubled opening quote and a stray closing one, and the boss text runs the instruction outside the memo. The office screen is lovely, though: the building, the lift, the desk, the comics and the stickers all make me want to keep going. Each play screen is a lot to scroll through, though. I had to hunt for the one next step. Would I go on? Yes, to see the Advanced floor, but I would rather be told the next step in one line.

*Would change first:* Put a single next-step line at the top of each play screen and cut the repeated path lines, then fix the doubled quotes in the boss memo.

**After: Solid core rotation, and Jonas got bored of being told he is right.** Jonas here. I broke the A1 boss on purpose, the game caught it, I fixed it and moved on. Priya and Daniel give short, dry feedback that I actually liked. The comics land and the office page is a nice thing to look at after each problem. What annoyed me: the title stayed 'New joiner' after I became a Consultant, and one comic line talks about a switch I never found. Would I keep going? Yes, if only to see how the GLM rotation plays out.

*Would change first:* Make the title follow the rank, or label it as a separate career title, so the status block and office header stop contradicting each other.

### Bea, party-game player (p27)

| | Clarity | Readability | Look | Feedback | Control | Total /50 |
|---|---|---|---|---|---|---|
| Before | 5 | 4 | 8 | 8 | 4 | 29 |
| After | 5 | 6 | 8 | 6 | 6 | 31 |

**Before: Pretty and rewarding, but the next step is hidden behind a command I have to guess.** The building is the bit I'd show my mates: four floors, a little man in a lift, comics that actually make me laugh, and the stickers. Stamping the passport feels like a reward. Then it all goes flat. The Inbox says run switch, I typed switch, and nothing happened. I had to guess the department name. The next floor sat locked after I'd already signed the last one off. There's also so much small grey text under every desk that my attention wandered off. I'd keep going because the comics are good, but I'd quit if I got stuck on that switch again.

*Would change first:* Make 'switch' work with no argument, or have the Inbox name the exact next command, e.g. 'Run python play.py switch claims'.

**After: Lovely office, muddled scoreboard.** The office picture is the best bit. I could see my floors and where I was standing, and the SIGNED comic made me grin. My attention span is short, so the skip and review loop was fine for me. But the scorecard lies: it says no bosses cleared and 0 percent right under a line saying Core signed off at 100 percent. The passport is four question marks and nobody tells me what fills them. The title still reads New joiner when my badge says Consultant. I would keep going for the stamp, but I would stop trusting the numbers.

*Would change first:* Make the KPI scorecard match the review (Habits 100%, bosses cleared count) and say what fills the passport stamps.

### Aisha, completionist (p32)

| | Clarity | Readability | Look | Feedback | Control | Total /50 |
|---|---|---|---|---|---|---|
| Before | 6 | 4 | 7 | 8 | 6 | 31 |
| After | 6 | 6 | 8 | 7 | 7 | 34 |

**Before: Pricing signed off with a stamp, but the review contradicts itself.** Clear, tidy, and the building drawing is the best thing on the page: I can see Pricing go green and the lift wait for me. The XP, stickers and passport all move after each sign-off, which I like. But I counted the checklists and they do not agree. Pricing Advanced listed all five problems as 'not yet rated', then Priya passed it anyway and stamped my passport. The CFO's note opens with two quote marks and carries an instruction inside it. The text is dense and the icons are unlabelled. I would keep going, but I want the sign-off to mean what it says.

*Would change first:* Make sign-off wait for every manager rating, or state on the review screen that the rating is optional before the passport stamps.

**After: Pass screens are clear, but the stamp and Ready-to-send steps muddle the sign-off.** I liked the pass messages. Core and Advanced both print PASSED with the score and habits, and the office page is tidy, with the building, stickers and KPI bars all readable. What annoyed me: the building says Core earns the stamp, but my count stayed at 0/4 until Advanced. Then I have to run rate after the review has already passed, and the score moves from 6/6 to 8/8 with no note at sign-off. Clear lines for each step would fix it. I would keep going, but I'd want a checklist for what's still open.

*Would change first:* Make the stamp and the Ready-to-send step show on the sign-off screen itself, so the count goes 0/4 to 1/4 at the exact moment the stamp is promised on the page.

### Ben, sceptical data analyst (p39)

| | Clarity | Readability | Look | Feedback | Control | Total /50 |
|---|---|---|---|---|---|---|
| Before | 5 | 4 | 6 | 3 | 6 | 24 |
| After | 7 | 4 | 5 | 3 | 7 | 26 |

**Before: Clear brief, buried under decoration, and the hints cannot be trusted.** Right, I read Priya's brief first and it did its job: deliverables, the Wednesday deadline, the tie-out rule, all plain. Then I opened the office page. The building, the staff ID, the rotation passport with three question marks and the stickers are decoration I scrolled past. The KPI scorecard says 0% and I still could not tell what it measures. The hints then gave me a day count that is wrong and leaned on one answer to a question the card calls open. Would I go on? Only for the tie-out, which is real work. The XP and passport are a waste of my time.

*Would change first:* Put the next action and the brief's one real question at the top of the page; cut the staff ID, passport and stickers until they mean something.

**After: Clean start, then a page that wants too many rewards.** Clean start, and the next step is never in doubt: the mission list and the Next line say what to do. But the brief reads like a real manager's email, and the hints read like a crib sheet, and I don't trust either one. Stickers, a passport and a building with floors I can't enter yet are gamification for people who need a reward to open Excel. I'd give it one more problem, probably not two. The comics are cute once. The score is a percentage I haven't earned, so it's just noise to me.

*Would change first:* Hide the building, stickers and passport until something is earned, and show only the next mission and the desk score on the office page.

### Omar, speed-reader with little patience (p41)

| | Clarity | Readability | Look | Feedback | Control | Total /50 |
|---|---|---|---|---|---|---|
| Before | 4 | 3 | 7 | 6 | 4 | 24 |
| After | 6 | 3 | 7 | 7 | 6 | 29 |

**Before: Pretty office, but I was told to type commands into a terminal to move on.** The building picture is the best thing here. I saw the green ticks, the lit Pricing floor and the comic strips, and I knew where I was at a glance. The trouble is the next step. The inbox says Run python play.py review, the comic says the same thing, and the missions say go and ask Claude instead. I read the first line of everything and the first line kept telling me to type something. Passing review gave me a PASSED stamp at 100% that I had not really earned. I would keep going for the strips and the desk, but I would not know which command to trust.

*Would change first:* Put the next action on the page as a button (Run review, Start next problem) with one plain line above it, and drop the terminal command text from the inbox and comics.

**After: Core is clean, but the office page talks over itself.** I skimmed it like I skim everything, and the first line got me through. The missions gave me one clear job each, the bosses paid off, and getting promoted five times felt fine. The floor drawing is the best thing on the page: I can see where I am without reading a word. The problem is the scorecard. It says No bosses cleared yet in amber, right under a line saying Core signed off at 93 percent. I cleared all five and it still tells me nothing. The mission text is too long for someone who reads one line. I would keep going, but I would skip most of the page.

*Would change first:* Fix the scorecard headline so it agrees with the Core result, and cut the mission briefs down to one line of action.

### Raj, optimiser (p43)

| | Clarity | Readability | Look | Feedback | Control | Total /50 |
|---|---|---|---|---|---|---|
| Before | 5 | 4 | 7 | 6 | 6 | 28 |
| After | 7 | 6 | 7 | 8 | 6 | 34 |

**Before: Pretty building, cluttered first screen, and the decision card pays nothing I can see.** Raj here. I play factory games for the XP per effort, and this one won't let me optimise a choice. The card says both answers are defensible and never says what either is worth, so there is no call to hunt, only a flag if the files disagree. The flag comes late, after the boss is saved. The office page looks good: the building, the desks and Priya's office read at a glance. But the first screen is a wall of small text, locked boxes saying 0/23 and 0/26 over and over, and a clipped 'programme de...' label. I'd keep going for the comics, not the numbers.

*Would change first:* Cut the office page to the current floor and show the card mismatch as soon as the files disagree.

**After: Good calls, clear mismatch message, but the card is visible before the work.** I like that the game makes me commit to a call and then checks my files against it. The mismatch message from Priya is clear, and the Next line tells me exactly how to fix it. The boss rewards stack nicely with the +10 for the call, and the building page with the floors and stickers is a good payoff. What annoyed me: the decision card shows before the numbers exist, so I can pick a tail without having built a triangle, and I can change calls without knowing what that does to a boss I already cleared. I would keep going, but I would want XP per minute of work shown next to each mission.

*Would change first:* Hide the decision card until the mission files pass the check, or say 'you can answer this after the numbers are built', so the call is made on evidence and not before the work.

### Hannah, anxious beginner (p44)

| | Clarity | Readability | Look | Feedback | Control | Total /50 |
|---|---|---|---|---|---|---|
| Before | 5 | 4 | 7 | 6 | 4 | 26 |
| After | 6 | 5 | 7 | 6 | 5 | 29 |

**Before: Friendly office, but I never know if I can safely undo.** I like the building and the comic, and the page tells me where I am. But I was scared to press redo: it cut my missions from 8 to 3 while XP stayed at 185, and I could not tell whether I had lost progress. Hints quietly stop at 3 of 3 and keep repeating the last one, so I do not know whether there is more help. The CFO hint says an actuary would reach for earned, while the card says either is fine, which left me unsure which to pick. The boss message said to check 'the last cell you changed', and I had no idea which cell that was. I would keep going because the page encourages me, but I would be nervous every time I made a mistake.

*Would change first:* Make redo and the boss mismatch message spell out exactly what is kept and what resets, with the named check that disagrees.

**After: Clear enough to recover, but the hints leave me stranded.** I liked that the card told me plainly that the only wrong move is files that disagree with my call, and Priya named the exact mismatch when I picked Earned but the files said Written. The office page is busy but I could find my place: Pricing, floor 1, with a 'you are here' marker. What annoyed me was the hints. When my boss failed, the one hint that mattered ('check the last cell you changed') was on the play screen, and the hint command kept replaying an old pandas primer. And the player and the Head of Pricing are both called Daniel, which made me stop and reread. I would keep going, but I would be nervous at the first hard boss.

*Would change first:* Make 'hint' show the boss-specific nudge while a boss is failing, and say when no hints are left, instead of replaying Hint 3.

### Kwame, mobile-only player (p47)

| | Clarity | Readability | Look | Feedback | Control | Total /50 |
|---|---|---|---|---|---|---|
| Before | 5 | 4 | 7 | 7 | 4 | 27 |
| After | 6 | 5 | 7 | 7 | 7 | 32 |

**Before: Honest desktop picture, but on my phone and in the titles it stops making sense.** The desktop office page looks good to me. The building picture is clean, and the stamps and comic strips give me something to aim for. On my phone it is a 3300-pixel scroll, with 59 labels under 9px, so I cannot read the desk or the floors with one thumb. Then the numbers contradict each other: problems say promoted beside half-empty bars, and my rank changes between Specialist, Consultant, Two-role analyst and Analyst on one screen. The scorecard says no bosses cleared while Reinsurance is signed off. I would keep going because the comics are funny, but I would stop trusting the numbers. One line saying what to do next, with a big tap target, would help the most.

*Would change first:* A single fixed "Do next" bar at the top of the phone page, with the rank and title shown once, so the player always knows the next step and their title.

**After: Lock logic holds up, but the stamp rule is a guessing game.** Phone-first, one thumb: the Next bar and the lift told me where to go every time, and the locks matched the building right up to Capital. I skipped through four floors and the picture never lied. My problem is the stamp rule: the card says Core sign-off earns a stamp, but I had zero stamps after two floors signed off. I had to work out that Advanced is what counts. The screen is cramped and busy. The desk, the KPI card and the comic all crowd the building, which I had to scroll past to find the progress. Stamp text spills outside the rings. I would keep going because the floors unlock nicely, but I read those lines twice on the desktop.

*Would change first:* Replace "Both earn the stamp" with one line saying a floor's stamp comes from signing off its Advanced (B) floor.

### Ingrid, crossword and quiz fan (p48)

| | Clarity | Readability | Look | Feedback | Control | Total /50 |
|---|---|---|---|---|---|---|
| Before | 6 | 5 | 8 | 6 | 4 | 29 |
| After | 8 | 5 | 7 | 6 | 7 | 33 |

**Before: Pretty building, but the progress numbers lie to me.** The office page is the best thing here. I can see where I am, the comics are funny, and the passport makes me want to rotate. But the scoring lies. I reset the department and got my 70 XP straight back the moment I typed play. That is not a reset, it is a rebate. Redo says it clears no XP and then keeps 70 next to 0 of 25 missions. I like a puzzle with fair rules, and these rules are not fair yet. I would keep going, but I would not trust the XP.

*Would change first:* Make reset and redo say exactly what they keep and what they clear, in one line, before they ask, and make play agree with status afterwards.

**After: Undo saved me, but the comics do not know I redid anything.** I redid my first problem to see what would happen, which is what a careful analyst does. The redo was honest: it told me the XP stayed, my old files were saved as attempt1, and I had to type yes. Good. Reset then undo put everything back to 170 XP, which made me trust the tool. But when I cleared the boss a second time, the game gave me the same comic again, and the gallery counts it twice. That is the sort of thing that makes me stop trusting the number. The next-step bar was always clear, and I never had to guess what to do. The office page is busy. The sticker badges need their names printed on them, and I would have liked to see the readme shorter. I would keep going.

*Would change first:* Stop the comic strip from firing again on a redo, or label repeat strips with the attempt number, and make the gallery count real strips only.

### Fatima, busy manager (p50)

| | Clarity | Readability | Look | Feedback | Control | Total /50 |
|---|---|---|---|---|---|---|
| Before | 5 | 4 | 7 | 5 | 5 | 26 |
| After | 6 | 5 | 7 | 7 | 6 | 31 |

**Before: Pretty, long, and I had to hunt for what to do.** I came back after two weeks and the first screen is a big drawing of a building. I had to scroll past it to find the boss in the Inbox, and the phone version is a very long page with labels I could not read without zooming. The comic and the boss note were easy to follow, and the note telling me to run a command in a terminal was clear enough. But the mission boxes and stars need a legend, and the decision-card step was easy to miss. I would keep playing, but only once the next task sat at the top.

*Would change first:* Put the Inbox boss card, with the next command, at the very top of the page, and move the building drawing below it.

**After: Lovely comics, but I came back to a wall of numbers.** Two weeks away and I still knew where I was within a minute: the yellow Next bar and the comic panels are clear, and the boss XP breakdown is the kind of thing I like. But the page is huge on my phone, and by the time I scrolled to my staff ID I had forgotten why I'd opened it. The sticker wall was full after one boss, which made the stamps count on the status line feel pointless. I'd keep playing for the comics, not for the scores, and I'd want the page shorter.

*Would change first:* Shorten the phone office page so the Next bar, the current floor and the staff card come first and the scorecard and desk sit below them.

### Olivia, idle-game fan (p53)

| | Clarity | Readability | Look | Feedback | Control | Total /50 |
|---|---|---|---|---|---|---|
| Before | 5 | 4 | 7 | 6 | 4 | 26 |
| After | 5 | 4 | 8 | 8 | 5 | 30 |

**Before: Pretty office, lovely XP pops, but the advice runs out right when I need it.** I like the building. Floor by floor, the lift, the desk meter climbing: it looks like a clicker's base and I can see where I'm going. The +85 XP pops and the comic strip after each boss were the best bit, the numbers jump and I wanted the next boss. But the text is a wall. Every mission card is a paragraph of hints, and the header XP is tiny next to all the boxes. Then on A2 I got stuck. The game told me to make my files and my call agree and didn't say which cell. Its one nudge sent me to a formula hint. I'd have quit there. I'd come back tomorrow for the next boss, but only if the next step was obvious.

*Would change first:* Make the stuck-state message name the exact cell to change (IncludeApproved on Inputs, set to N) and make the nudge open that hint instead of the formula hint.

**After: Lovely floor, bad loops.** I like the numbers. Every mission gave me XP, and the promotion banner made me grin. The office floor is cute, and I want to see my Pricing floor fill up. But the Next line kept telling me to check my file, and play just showed the same mission again. Twice I stared at the same screen wondering if my save counted. Too much text on each screen too. I'd come back tomorrow for the promotions, but I would get annoyed fast without something that really checks.

*Would change first:* Make the Next line show a real check result (pass or fail per item) after saving, and stop repeating the same screen when nothing has changed.

### Patrick, old-school text-adventure player (p54)

| | Clarity | Readability | Look | Feedback | Control | Total /50 |
|---|---|---|---|---|---|---|
| Before | 5 | 6 | 7 | 6 | 4 | 28 |
| After | 6 | 7 | 7 | 6 | 7 | 33 |

**Before: Good bones, but the grade does not match the words, and the course result vanishes.** I like that the review shows each problem's reasons in one line and that rate refuses early with a reason. The office map is a fun place to be and the comics land. But I can rate A4 Not yet and the screen still says Exceptional, and after the Core course closes my 89% just disappears and the KPI card says no bosses cleared. The rate command guesses which course I mean. I would keep going, but I would stop trusting the number on the card.

*Would change first:* Show the Core result and the grade wording next to the rating so a Not yet can never sit under an Exceptional label, and make rate take the course name.

**After: Rating works and is easy to use, but the review hides what a Not yet cost me.** The office page tells me what to do: the yellow NEXT line, the floor map and the stamp row are clear, and the comics make the manager feel like a person. Rating the boss was satisfying. Ready to send took the score to 100 percent and the KPI card said Exceptional. Then I typed Not yet and it dropped to Strong, but the review still ticked every check as passed, so I could not tell what I lost. The rate command refuses early ratings politely and tells me what to do. I would keep playing, but the review should name the lost point.

*Would change first:* When a rating drops, name the lost point in the review line, for example "-2: edits", instead of ticking all five checks.

### Arthur, simulation purist (p58)

| | Clarity | Readability | Look | Feedback | Control | Total /50 |
|---|---|---|---|---|---|---|
| Before | 5 | 6 | 6 | 7 | 5 | 29 |
| After | 6 | 6 | 7 | 6 | 6 | 31 |

**Before: A clear building and fair XP, but the promotion is a mystery and the rating steps do not connect to it.** I flew the Pricing floor from A1 to the A4 boss and the sums were honest: +110 XP, broken down to the point. The building diagram works and the 'Habits 100%' line tells me where I stand. But I cleared A4 and got promoted, then 'rate A4 notyet' lowered my score and changed nothing else. I could not tell what the promotion was waiting for. I would keep going because the detail is good, but the instruments are not wired to each other.

*Would change first:* Show a single line under the promotion banner saying what it still waits for (rating, edits or nothing), and make rate changes visibly update rank or title.

**After: Instruments that disagree, and a review that hides the miss.** The desk is tidy and the dials mostly read true. The Pricing floor, the KPI card and the sticker list all say what they mean, and I like that Stated it, Linked and No flags are spelled out where I can see them. Then the instruments disagree. The header says New joiner while the rank reads Consultant. The review says A1 is 5/6 and lists five things without saying which one I dropped. On a sim, an instrument that shows a number but not the fault gets switched off. I would keep going, but I would want the gauges to agree with each other first.

*Would change first:* Make the review line name the missed point, for example 'A1 5/6, missed: no hints (hint 1 used)', and make the header title follow the rank.

## Three improvements built from the reviews

1. **One clear next step.** Every terminal screen ends with a NEXT line, and the office page has a yellow bar with the
   same step and a Copy button. The Inbox moved to the top of the page. On a phone, the small drawings are replaced by lists.
2. **Less to read, and words explained.** The full brief appears once, and `python play.py mission` shows it again. Repeat
   screens are about 60% shorter. `python play.py words` explains the trade words in the current mission, and the page has
   the same list folded away.
3. **Safe to try things.** `redo` and `reset` say what is kept and what is cleared, and ask first. `undo` reverses either.
   After 12 hours away the game says where you left off. `calls` lists the judgement calls you made, for interview practice.

## Bugs fixed

- A learner's script that crashed, called `exit()` or had a syntax error could take the whole checker down. A deleted sheet
  or a file that wasn't a workbook did the same. Now only the checks that depend on it fail, with a message naming the problem.
- `reset` without an answer, and odd characters after `card`, crashed the game.
- Pricing mission B1.2 was credited, with 20 XP, before any work was done.
- Clearing a boss with a card that disagreed with the files still paid the first-try bonus.
- `redo` of a problem you hadn't finished moved you past unfinished ones.
- The office page said "Signed off!" before the review, and "Below the bar" while both bars were full.
- The scorecard didn't say which level it was about, so it looked as if a signed-off Core had been wiped.
- The review took points off without saying why. It now names each one: not first try, used a hint, or the habit missed.
- `hint` spent the no-hints bonus while the only thing open was the decision card.
- Repeating a problem added the same comics to the gallery again.
- A pricing hint counted 365 days in a leap-year policy.
- Tom had two surnames, letters had doubled quote marks, and empty cells were called "None".
- Phone: 59 labels were too small to read, and gallery speech bubbles were tiny.
- Unknown commands printed the whole help text. They now suggest the closest command.
- Smaller display faults: clipped labels, a passport stamp that ran over its ring, a long rank running off the staff card.

`python -m unittest playtest.test_game` runs 27 tests covering these.

## Not changed

These are choices about rules, wording or story, for the owner of the game to make.

- Every option on a decision card pays the same. (The other half of this complaint, that the answer could be changed
  afterwards, was fixed after the playtest: the card now locks once the boss's checks pass.)
- A manager's "Not yet" lowers the score a little and never blocks the sign-off.
- The career title (from stamps) and the rank (from bosses) are separate, and several bots read them as a contradiction.
- Hint 1 of Pricing A1 leans towards one answer to a question the card calls open.
- After `reset`, finished work that is still in your files is paid again.
- The card in Capital A4 can't tell when your files disagree with it, because both options accept the same evidence.
- Hints are still long.

## Not checked

- Excel on Windows, and browsers other than Chromium.
- The PivotTable check in Claims A2 was skipped in the model-answer run, because the model answer has no PivotTable that can be made here.
- Real work by a learner. Every file came from a stand-in or from the model answers.

## Findings from the first round

| Verdict | Finding | Players |
|---|---|---|
| confirmed | Phone page labels too small to read | 21 |
| confirmed | Phone comic gallery speech bubbles are too small to read | 5 |
| confirmed | Boss screen says every check passes and also three checks without progress | 2 |
| confirmed | redo of a later problem silently jumps progress past unfinished ones | 2 |
| confirmed | A2 boss stalls: nudge sends player to the wrong hint | 1 |
| confirmed | Boss letter has doubled quote and stray quote mark | 26 |
| confirmed | Office page text clipped and status words unexplained | 6 |
| confirmed | Unknown commands dump the whole help text with no error | 4 |
| confirmed | rate N is ambiguous and the error text is unhelpful | 3 |
| confirmed | KPI card says 'Below the bar so far' while both bars are full | 3 |
| confirmed | Score and 'Your desk' gauges use terms that are not explained on first sight | 2 |
| confirmed | First-try bonus awarded after a flagged mismatch | 1 |
| confirmed | Office page shows "Signed off!" before the review has passed | 1 |
| confirmed | Core sign-off says the score can still be lifted at 100% | 1 |
| confirmed | B1 loses a point in the review with no reason shown | 1 |
| confirmed | Habits not tied to where to act | 1 |
| confirmed | Next floor stays locked after Pricing Core shows Signed off | 1 |
| confirmed | Habits shown as six items, but the Flawless rule refers to 'the three habits' without naming them | 1 |
| confirmed | Hint 1 gives a wrong day count for a leap-year policy | 1 |
| confirmed | Priya and Tom change title and surname between floors | 1 |
| confirmed | Invalid decision-card choice is silently ignored | 3 |
| confirmed | Desk and rotation passport give no clue how to earn them | 3 |
| confirmed | Long file path breaks mid-word in the inbox | 2 |
| confirmed | Mission B1.2 credited before B1.1 in Advanced | 2 |
| confirmed | Review header names the wrong floor and desk | 2 |
| confirmed | Mismatch text shows float artefacts and a blank state | 1 |
| confirmed | Office log doubles the department name | 1 |
| by-design | Redo drops the mission count but keeps the XP | 5 |
| by-design | Reset does not stick: the next play re-awards 70 XP from the old work files | 3 |
| by-design | Manager ratings can only lower the score, so honest ratings are punished | 3 |
| by-design | Promotion message says promoted, then asks for a review | 3 |
| by-design | Bare 'switch' does not move the player to the next floor | 1 |
| by-design | A1 hint 1 contradicts itself on which premium is the default | 11 |
| by-design | Review says PASSED while every problem is marked 'not yet rated' | 4 |
| by-design | Header rank and mission line disagree on the same screen | 4 |
| by-design | Title stays 'New joiner' after promotion to Senior Analyst | 3 |
| by-design | A1 decision card says both bases are fine but the brief says a wrong basis would be wrong | 2 |
| by-design | Decision cards read as boilerplate with no visible consequence | 2 |
| by-design | One cleared boss gives Score 100% Exceptional while four bosses remain | 2 |
| by-design | redo 4 drops A4 missions and leaves the earlier promotions in place | 1 |
| by-design | Staff ID badges and 100% habit score look fully earned after only two bosses | 1 |
| by-design | Desk and habit badges contradict each other after stand-in typed/flag work | 1 |
| by-design | Desk says Clean while the CFO decision card is still open | 1 |
| by-design | hint prints the full hint at once and spends the no-hint bonus with no confirm | 1 |
| by-design | Review passes with rated and unrated problems mixed, rating unclear | 1 |
| by-design | Core review and KPI card reset to zero when Advanced (B) opens | 1 |
| by-design | status omits the 'Still to fix' checklist that play shows | 1 |
| by-design | A1.5 omits the GBP impact column the brief requires | 1 |
| by-design | Status ignores finished work until play runs | 2 |
| by-design | Redo message says the next review counts a redo but the old score vanishes | 1 |
| by-design | Hint cost is shown only after the hint is used | 1 |
| by-design | A2 cleared strip is a single panel while the other cleared strips have two | 1 |
| by-design | Rank label drops '(day one)' after first boss without explanation | 1 |
| by-design | KPI scorecard says no bosses cleared on a floor with a signed-off Core | 1 |
| by-design | work undo leaves A1 ticked and the mission count at 4/25 while the boss says 4 of 14 checks pass | 1 |
| by-design | Strip timestamps and decision dates do not fit the story timeline | 1 |
| opinion | Jargon never explained: GWP, UPR, on-level, parallelograms | 6 |
| opinion | Hints run out silently and repeat the last tier | 3 |
| opinion | Claims hints show code stub text instead of guidance | 1 |
| opinion | Boss brief sends a phone player to shell and files | 1 |
| opinion | A3 hint argues against tail 1.000 that the card calls defensible | 3 |
| opinion | Mismatch message does not say which side to change | 3 |
| opinion | A files-versus-call mismatch is flagged only after the boss is saved | 2 |
| opinion | Every command reprints the whole screen, so the same brief repeats | 1 |
| opinion | Manager mood stays 'pleased' after a 'Not yet' rating | 1 |
| opinion | No 'since you were last here' recap after a break | 1 |
| opinion | Phone page runs over 3500px with very little on each screen | 2 |
| opinion | Mission tiles use a row of unlabeled checkboxes with a lone star | 2 |
| opinion | Jargon in comic with no gloss | 1 |
| opinion | Review advice gives no visible follow-up | 1 |
| opinion | Advanced sign-off does not name the next floor | 1 |
| opinion | Boss advice repeats with no progress until a card answer is typed | 1 |
| opinion | Promotions come after only three bosses | 1 |
| opinion | 'promoted' in status is unexplained jargon | 1 |
| opinion | play never lists the command set for a returning player | 1 |
| opinion | A1 hint 2 gives the full earned-days formula before the mission is attempted | 1 |
| refuted | Boss failure hint points at no specific cell | 4 |
| refuted | Save progress rolled back to an earlier state between calls | 1 |
| refuted | Terminal progress bar and office mission row disagree on A1 and A2 slot counts | 5 |
| refuted | Cleared strips credit 'COMMITTEE' instead of a named character | 3 |
| refuted | After 'work all' the boss problem does not advance; status and office page are unchanged | 1 |
| refuted | A3 tail: '1.000' card vs '1.00001' file mismatch persists after work all | 1 |
| refuted | skip N reports boss cleared while boss is still open | 1 |
| refuted | BOSS-A2 cleared right after the decision was changed, with no file change | 1 |
| refuted | 'you are here' marker stuck on a finished variant | 1 |
| refuted | 'work next' repeats '2 of 5 steps' with no visible progress for several calls | 1 |

## Findings from the second round

| Verdict | Finding | Players |
|---|---|---|
| confirmed | KPI scorecard says no bosses cleared and 0% after sign-off | 2 |
| confirmed | Reinsurance hints and mission text assume trade vocabulary | 2 |
| confirmed | Office page says Core earns the stamp; stamps stay 0/4 until Advanced | 4 |
| confirmed | Hint gives an old step while the blocker is the card | 2 |
| confirmed | Review score hides which habit point was missed | 2 |
| confirmed | Comic strips repeat after a redo, and the gallery counts the repeats | 1 |
| confirmed | Office page is very long and the left column goes empty under Missions | 2 |
| confirmed | Garbled feedback line on B1 review | 1 |
| confirmed | Passport stamp text spills past the stamp ring | 1 |
| confirmed | Building cards wrap awkwardly on phone | 1 |
| by-design | NEXT line repeats the same command after 'card' is left unanswered and after work all | 2 |
| by-design | Stickers say No flags and Flawless while the desk shows a flag | 2 |
| by-design | Title stays 'New joiner' after promotion to Consultant | 4 |
| by-design | Rank rises on missions, not on the review | 2 |
| by-design | Decision card can be changed after the files are checked, for the same boss XP | 2 |
| by-design | Boss titles are questions that do not say what to do | 1 |
| by-design | Core sign-off says PASSED before the 'Ready to send' step, and that step later changes the score | 1 |
| by-design | Manager Not yet costs little and still scores Strong | 2 |
| by-design | Two different career titles shown at the same XP | 2 |
| by-design | 'Make your files match, save, and run python play.py' is not needed, since the boss passes without a save | 1 |
| by-design | redo gives 'isn't finished yet' for a problem whose boss is still open | 1 |
| opinion | Hints are a wall of code and jargon with no way to skim | 3 |
| opinion | Next banner does not name the file or folder to open | 1 |
| opinion | Jargon on the page with no explanation at first sight | 3 |
| opinion | Desk and passport stickers give no path forward | 1 |
| opinion | A failed boss has no visible consequence or retry cue | 1 |
| opinion | Same 'run review' instruction repeated three times on the office page | 1 |
| opinion | Play output after a boss is a long wall of text | 1 |
| opinion | Decision card is shown and can be answered before the mission work | 1 |
| opinion | Rate usage text disagrees on the argument form | 1 |
| refuted | A1 hint pushes earned while the card says both are fine | 2 |
| refuted | Card mismatch: NEXT line gives no way to resolve | 2 |
| refuted | Comic cleared-strip line 'The switch really drives it' is unclear | 2 |
| refuted | Learner and Head of Pricing share the name Daniel | 1 |
| refuted | A2 boss cleared in play but not ticked on page or status; counter 9/25 | 1 |
| refuted | Returning player gets no 'where you left off' line | 1 |
| refuted | Brief lists deliverables no mission I read asks for | 1 |
| refuted | Step counter disagrees with completed missions | 1 |
