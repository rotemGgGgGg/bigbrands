# The paper run on a Windows server (VPS)

What runs on the server: NinjaTrader 8 with AlgoBook (7 NQ legs, Sim101, Tradovate live data) and gotobi_live.py once a day.
Paper only (Sim101). On Lucid accounts execution must be manual (research/pipe/LUCID_RULES.md) - AlgoBook never trades Lucid.
Requirements: Windows (Server 2019/2022 or 10/11), 4 GB RAM or more, 30 GB free disk. Linux cannot run NinjaTrader 8.

## 1. Connect (from your PC)
Start -> "Remote Desktop Connection" -> the server's IP -> user and password from the provider's email.
In the server: Settings -> Time & language -> time zone stays as it is (AlgoBook uses New York time from the data).

## 2. Install (inside the server, Edge browser)
- NinjaTrader 8: ninjatrader.com -> Download -> install -> log in with your NinjaTrader account.
- Git for Windows: git-scm.com -> defaults.
- Python 3.12: python.org -> tick "Add python.exe to PATH".
Then in a Command Prompt:
    cd C:\
    git clone https://github.com/rotemgggggg/bigbrands
    cd C:\bigbrands
    git checkout claude/serene-fermi-4483ji
    pip install pandas numpy
(git asks you to sign in to GitHub in the browser once.)

## 3. NinjaTrader
Follow ninja/ALGOBOOK.md "One-time setup" steps 2-5 (Tradovate connection, compile AlgoBook.cs from
C:\bigbrands\trading-bot\ninja\AlgoBook.cs, MNQ 1-minute chart, 7 instances on Sim101). Contracts per leg: run this on
your PC (it needs the research data, which is not on the server) and type the table into the 7 instances:
    cd C:\Users\User\bigbrands\trading-bot\research
    python lab\algo_sizes.py 50000 normal
Tradovate: if Flow on your PC uses the same login, check that both can stay connected at once; if one kicks the other,
keep only the server connected during market hours.

## 4. Keep it running
- Power: the server never sleeps; still, in NinjaTrader Tools -> Options -> General untick anything that closes it.
- Windows Update: Settings -> Windows Update -> Advanced -> Active hours 00:00-23:59 is not possible; instead set
  "Pause updates" for 5 weeks and restart it yourself on Saturdays.
- Auto-start after a reboot: Task Scheduler -> Create Task -> trigger "At log on" -> action: NinjaTrader.exe.
  The strategies re-enable themselves only if "Enable" was saved in the workspace: File -> Workspaces -> Save.

## 5. Gotobi once a day (Task Scheduler)
Create Task -> trigger Daily 05:00 Israel time -> action:
    Program:   python
    Arguments: C:\bigbrands\trading-bot\ninja\gotobi_live.py
    Start in:  C:\bigbrands

## 6. Once a week (Saturday)
    copy "%USERPROFILE%\Documents\NinjaTrader 8\algobook_journal.csv" C:\bigbrands\trading-bot\ninja\live\ninja_journal.csv
    cd C:\bigbrands
    python trading-bot\ninja\live_build.py
    git add trading-bot\ninja\live trading-bot\edge-lab\public\data\live.json
    git commit -m "paper run week"
    git pull --no-edit
    git push
Then tell Claude: it checks every entry against the rule and updates Edge Lab.

## 7. Moving to another server later
Same steps 1-5 on the new one; copy algobook_journal.csv and ninja\live\gotobi.csv across. Move on a weekend.
