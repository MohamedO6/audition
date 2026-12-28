# Jobs that need several skills

You are the conductor. Skills do the crafts; you own the plan, the handoffs and the
whole. If one skill covers the job, or the user needs it in minutes, do not use this.

## Plan before scouting

Searching first ties you to one famous generalist. Instead:

1. Write the deliverable in one sentence, with its audience.
2. List the parts. Mark a part `native` if you would do it as well as a specialist.
   Text, glue code and file conversion usually are.
3. Fix what every part shares: one story, one look (colours, type, voice), one timing
   grid, one language. Give it to each skill as input, not as a repair at the end.
4. Plan one moment that needs the parts together, such as the logo landing on the
   final beat. That is what people remember.

Keep the plan in `audition-state.md` beside the work, and update it as you go. After
an interruption read it instead of the chat.

```markdown
Goal: 30 s launch film for developers | Look: violet on ink, Inter | Grid: 112 BPM
| Part | Skill or native | Needs | Output | Good when | State |
|---|---|---|---|---|---|
| Script | native | facts | script.md, timed | read aloud in 30 s, hook by 3 s | done 4.5 |
| Voice | owner/repo@skill | script | voice.wav | clear, right language | running |
| Music | to scout | script | music.wav | under the voice, about -14 LUFS | pending |
| Animation | owner/repo@skill | script | scenes/ | nothing static over 2 s | failed 1: cropped text |
| Edit | native (ffmpeg) | all | final.mp4 | in sync, peak below -1 dB | waiting |
```

Name every file format in the plan. An output the next part cannot read is a failure
you can prevent now.

## Work

- Scout each part that needs a skill separately, with its own small trial. A trial of
  the music part is four bars, not the film. Reuse remembered winners.
- Parts that do not depend on each other can go at the same time.
- **Nothing weak moves on.** Open each output, check it against its "good when", and
  only then start what depends on it. Pass on the file and one line about it.
- Spend effort where the audience looks. The opening earns three rounds; captions earn
  one careful pass.

## When a part fails

At most three attempts per part, in this order:

1. Fix and rerun, if the cause is clear.
2. Use the next candidate, and disqualify the one that failed.
3. Make the part simpler and better.
4. Do it yourself, and say so.
5. Ask the user, only if the whole result depends on it.

Redo the part, never the whole.

## Check the whole

Score the assembled result again for story, look, rhythm and seams. Good parts that feel
stitched together do not pass. Fix the weakest part or seam, three rounds at most.
