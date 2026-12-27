"""Targeted research profiles. These do not establish model calibration or data coverage."""
import re

# Each profile supplies 7 research queries after the common fixture discovery query.
PROFILES = {
 'soccer': (
  r'\b(?:soccer|premier league|champions league|la liga|bundesliga|serie a|ligue 1|manchester united|man united|man utd|real madrid|barcelona|arsenal|fifa|uefa)\b',
  ('last 5 10 20 results home away opponent-adjusted form xG xGA xPoints Elo',
   'confirmed predicted lineups injuries suspensions minutes restrictions club press conference latest news',
   'non penalty xG post shot xG shot quality PPDA field tilt progressive passes set pieces goalkeeper tactics',
   'rest schedule travel pitch weather referee fouls cards competition incentives',
   'player shots shots on target assists xA goals minutes role last 5 10 20 30 match logs corners cards',
   'current decimal odds 1X2 handicap totals team totals corners cards player markets fixture',
   'contradictory evidence opponent adjusted weaknesses tactical matchup low block pressing lineup changes')),
 'nba': (
  r'\b(?:nba|wnba|basketball|euroleague|lakers|celtics|knicks)\b',
  ('offensive defensive net rating pace last 5 10 20 home away schedule strength',
   'official injury report starting lineup availability minutes restriction rotation news',
   'eFG true shooting usage on off lineups transition half court pick and roll shot profile matchup',
   'back to back rest travel altitude workload coaching rotations blowout risk',
   'player points rebounds assists threes minutes usage opportunity game logs last 5 10 20 30',
   'current decimal odds moneyline spread totals team totals quarters player props exact lines',
   'contradictory evidence pace changes opponent strength injury usage redistribution garbage time')),
 'nfl': (
  r'\b(?:nfl|american football|super bowl|quarterback|kansas city chiefs|buffalo bills)\b',
  ('EPA per play success rate DVOA last 5 10 20 opponent adjustment home away',
   'official injury report active roster starting quarterback offensive line practice availability',
   'CPOE pressure sack coverage rushing passing efficiency drive efficiency red zone special teams',
   'rest travel weather wind surface coaching fourth down pace schedule playoff incentives',
   'player snaps routes target share air yards carries red zone touches game logs bonuses',
   'current decimal odds moneyline spread totals team totals player yards receptions touchdowns',
   'contradictory evidence turnover regression line injuries game script efficiency opponent strength')),
 'tennis': (
  r'\b(?:tennis|atp|wta|challenger tour|grand slam|wimbledon|sabalenka|alcaraz|sinner|djokovic|medvedev|zverev)\b',
  ('surface adjusted Elo opponent quality recent form last 5 10 20 surface match logs',
   'injury retirement withdrawals medical concerns tournament press interviews latest news',
   'first second serve points won return points won hold break aces double faults tiebreak surface',
   'surface indoor outdoor altitude ball court speed workload match duration travel rest format',
   'aces double faults games sets break point statistics historical match logs',
   'current decimal odds match winner sets games handicaps totals exact market format',
   'contradictory evidence surface matchup return quality fatigue sample size retirement risk')),
 'mlb': (
  r'\b(?:mlb|baseball|world series|starting pitchers|yankees|dodgers)\b',
  ('last 5 10 20 team form wRC+ xwOBA opponent adjusted batting splits home away',
   'confirmed starting pitchers batting order injured list bullpen availability roster news',
   'pitcher xERA FIP xFIP SIERA K BB barrel rate pitch mix velocity platoon defensive quality',
   'bullpen workload pitch count rest ballpark factors weather wind roof umpire travel',
   'pitcher strikeouts outs earned runs batter hits total bases plate appearances recent logs',
   'current decimal odds moneyline run line totals first five innings pitcher batter props',
   'contradictory evidence bullpen leverage regression platoon lineup uncertainty sample size')),
 'mma': (
  r'\b(?:mma|ufc|boxing|bellator|pfl|fight night|kickboxing)\b',
  ('opponent quality record recent results division rankings inactivity age career trends',
   'official fight card replacements injuries training camp availability weigh in reports',
   'aggregate strike and takedown statistics defensive rates round pace decision finish history',
   'weight class rules scheduled rounds travel altitude notice period judging history',
   'historical round outcomes method of victory duration statistics recent bouts',
   'current decimal odds winner method round totals fight duration settlement rules',
   'contradictory evidence opponent quality small sample inactivity uncertainty judging variance')),
 'darts': (
  r'\b(?:darts|pdc|darts premier league|world darts|littler|van gerwen|humphries)\b',
  ('last 5 10 20 results opponent quality three dart average first nine average ranking',
   'official draw tournament schedule withdrawals player availability recent interviews',
   'checkout percentage doubles efficiency 180s per leg scoring visits hold break leg starts',
   'best of legs sets format starting throw stage conditions rest tournament workload',
   'player 180s checkout highs leg counts scoring consistency historical match logs',
   'current decimal odds winner leg handicap total legs 180s checkout market format',
   'contradictory evidence checkout volatility opponent adjustment short format variance')),
}

def detect_sport(query, evidence=()):
    # Explicit unique sport in the query takes precedence. Otherwise require
    # consistent evidence on at least two different sources, not one snippet.
    from urllib.parse import urlsplit
    def matches(text):
        return {s for s,(pattern,_) in PROFILES.items() if re.search(pattern,text,re.I)}
    direct=matches(query)
    if len(direct)==1:return next(iter(direct))
    if len(direct)>1:return None
    counts={s:set() for s in PROFILES}
    for item in evidence:
        host=(urlsplit(item.get('url','')).hostname or '').removeprefix('www.')
        if not host:continue
        found=matches(str(item.get('title',''))+' '+str(item.get('content','')))
        if len(found)==1:counts[next(iter(found))].add(host)
    ranked=sorted(counts,key=lambda s:len(counts[s]),reverse=True)
    return ranked[0] if len(counts[ranked[0]])>=2 and len(counts[ranked[0]])>len(counts[ranked[1]]) else None
