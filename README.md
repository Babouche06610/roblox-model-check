<div align="center">

<img src="assets/banner.svg" alt="roblox-model-check, by BOX² Studio" width="100%" />

**Is there a backdoor in this free model? Check before you put it in your game.**

[How to use it](#how-to-use-it) · [What it finds](#what-it-finds) · [I found one](#i-found-one-what-now) · [What it can't do](#what-it-cant-do)

</div>

A free tree can contain three lines of code that give your whole game to a stranger. They are often pushed 200 spaces to the right, so you never see them in Studio. This finds them, shows the line, and explains it in plain words.

<img src="assets/demo.svg" alt="The checker finds code hidden behind 100 spaces in a free tree" width="100%" />

## How to use it

You need [Python](https://www.python.org/downloads/) 3.8 or newer, and nothing else.

1. Insert the model in an **empty place**, not in your game.
2. In the Explorer, right-click it, choose **Save to File**, and pick the type **.rbxmx**.
3. Download [`model_check.py`](https://raw.githubusercontent.com/Babouche06610/roblox-model-check/main/model_check.py), and open a terminal in the same folder:

```
python model_check.py model.rbxmx
```

It also reads a whole place saved as **.rbxlx**, and folders of `.lua` and `.luau` files (Rojo projects). Nothing is run, and nothing is sent.

## What it finds

**DANGER**: don't use the model before you understand the line.

| | Why |
| :-- | :-- |
| `require(1234567)` | Loads a module that its owner can change at any time |
| `loadstring` | Runs a text as code |
| `getfenv`, `setfenv` | Mostly used to hide which functions are called |
| Text written as numbers (`"\114\101..."`, `string.char(114, ...)`) | Hides a message. We decode it for you |
| Code pushed far to the right | Nobody scrolls there, and they know it |

**LOOK**: often honest, but ask yourself if a tree needs it.

Internet requests · Discord webhooks · teleporting players · asking players to pay · loading other models · a script that copies itself · unreadable lines

Comments are ignored, and the words between quotes don't count as code. We tried it on 278 scripts from six well-known open-source Roblox projects: one false alarm, an old module that uses `getfenv` honestly.

## I found one. What now?

1. **Delete the whole model**, not only the script. There may be others.
2. It was already in your game? Save the place as **.rbxlx** and check all of it. Then publish the clean version, and shut down the old servers.
3. **Report the model** on its page in the Creator Store.
4. Look at your game's settings: is HTTP access or third-party teleporting turned on without a reason?

## What it can't do

- **It does not prove that a model is safe.** It knows the common tricks, and a clever person can invent a new one. Read the scripts, and prefer creators you know.
- It does not read the binary files `.rbxm` and `.rbxl`. Save them again as `.rbxmx` or `.rbxlx`.
- It does not check what is behind a `require(number)`: this is exactly why it is a danger.

The best protection is still your own server code. If players can send anything to your RemoteEvents, start with [RateLimiter](https://github.com/Babouche06610/luau-snippets#ratelimiter).

## Contribute

You found a backdoor that it misses? [Tell us](https://github.com/Babouche06610/roblox-model-check/issues/new) and paste the code: it becomes a test, and everybody is protected. An honest script is accused? We want to know too.

If it saved your game, a star helps the next developer find it.

---

**The BOX² Studio team:** Babouche (founder, lead developer) · killian.maro (co-lead developer) · slimecarlate (CMO) · SirMacFrog (designer) · lilayo (administrator)

Made by [BOX² Studio](https://github.com/Babouche06610). Also: [luau-snippets](https://github.com/Babouche06610/luau-snippets) · [Discord](https://discord.gg/krqDb83zG6) · [Support us](https://buymeacoffee.com/box2studio) · MIT license. Not affiliated with Roblox Corporation.
