const fs = require('fs');

// دالة لإرجاع التاريخ بصيغة YYYY-MM-DD حسب فرق الأيام (-1 أمس، 0 اليوم، 1 غد)
function getDateStr(offset) {
  const d = new Date();
  d.setUTCHours(d.getUTCHours() + 3); // توقيت الرياض/صنعاء (+3)
  d.setUTCDate(d.getUTCDate() + offset);
  return d.toISOString().slice(0, 10);
}

async function fetchDayMatches(offset) {
  const dateStr = getDateStr(offset);
  // API مجاني عام من TheSportsDB لجلب مباريات اليوم (بدون مفتاح)
  const url = `https://www.thesportsdb.com/api/v1/json/3/eventsday.php?d=${dateStr}&s=Soccer`;

  try {
    const res = await fetch(url);
    if (!res.ok) return [];
    const data = await res.json();
    const events = data.events || [];

    return events.map(ev => {
      const hScore = ev.intHomeScore;
      const aScore = ev.intAwayScore;
      const hasScore = hScore !== null && aScore !== null && hScore !== '' && aScore !== '';

      let status = 'NS';
      if (ev.strStatus === 'Match Finished' || ev.strStatus === 'FT') status = 'FT';
      else if (ev.strStatus && ev.strStatus.includes("'")) status = 'LIVE';

      return {
        dayOffset: offset,
        home: ev.strHomeTeam || 'فريق 1',
        homeLogo: ev.strHomeTeamBadge || '',
        away: ev.strAwayTeam || 'فريق 2',
        awayLogo: ev.strAwayTeamBadge || '',
        time: (ev.strTime || '00:00').slice(0, 5),
        score: hasScore ? `${hScore}-${aScore}` : '0-0',
        status,
        channel: ev.strTVStation || 'غير محدد',
        commentator: '—',
        league: ev.strLeague || 'كرة القدم'
      };
    });
  } catch (e) {
    console.error(`Error fetching offset ${offset}:`, e.message);
    return [];
  }
}

async function main() {
  const [yesterday, today, tomorrow] = await Promise.all([
    fetchDayMatches(-1),
    fetchDayMatches(0),
    fetchDayMatches(1)
  ]);

  const all = [...yesterday, ...today, ...tomorrow];
  if (all.length > 0) {
    fs.writeFileSync('matches.json', JSON.stringify(all, null, 2), 'utf8');
    console.log(`Updated matches.json with ${all.length} matches.`);
  } else {
    console.log('No matches returned, keeping existing matches.json.');
  }
}

main();
