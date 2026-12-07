"""Our own synthetic rules export for tests (no third-party data). Ids are arbitrary on purpose."""


def date(i, d, m, wd="sat", y=2000):
    return (f'<record id="{i}"><string id="day_of_week" value="{wd}"/><integer id="day_of_month" value="{d}"/>'
            f'<string id="month" value="{m}"/><integer id="year" value="{y}"/></record>')


def window(a, b):
    return f"<record>{date('start_date', *a)}{date('end_date', *b)}</record>"


def comp(cid, level, teams, rounds, groups=1, up=None, down=None, extra=""):
    move = ""
    if up:
        move += f'<record id="promotion"><integer id="number_places" value="{up[0]}"/><large id="competition" value="{up[1]}"/></record>'
    if down:
        move += f'<record id="relegation"><integer id="number_places" value="{down[0]}"/><large id="competition" value="{down[1]}"/></record>'
    grp = f'<integer id="number_groups" value="{groups}"/>' if groups > 1 else ""
    return f"""<record><string id="file_type" value="comp"/><string id="type" value="division"/><large id="competition" value="{cid}"/>
 <integer id="fixture_rules_index" value="{level}"/>
 <record id="date_range"><string id="start_month" value="feb"/><integer id="start_year_offset" value="0"/><string id="end_month" value="dec"/><integer id="end_year_offset" value="0"/></record>
 <list id="initial_tv_money"><record><integer id="cash" value="100"/></record></list>
 <list id="stages"><record><string id="type" value="{'group' if groups > 1 else 'league'}"/><integer id="number_teams" value="{teams}"/><integer id="number_rounds" value="{rounds}"/>{grp}{move}
  <list id="schedule"><record>{date('start_date', 4, 'mar')}{date('end_date', 12, 'nov', 'sun')}</record></list></record>{extra}</list></record>"""


def fixture_rule(cid):
    return (f'<record><large id="competition" value="{cid}"/><list id="squad_selection_rules"><record><string id="type" value="max_squad_size"/>'
            f'<string id="compare_type" value="less_than"/><integer id="value" value="30"/></record></list></record>')


def required(cid, n):
    return (f'<record><large id="competition" value="{cid}"/><integer id="minimum_number_teams" value="{n}"/>'
            f'<integer id="maximum_number_teams" value="{n}"/></record>')


def base(top=100, low=200, cup=300, nation=766):
    return f"""<record>
<list id="files">
 <record><string id="file_type" value="nation"/><integer id="nation" value="{nation}"/>
  <list id="division_levels"><record><large id="competition" value="{top}"/><list id="verf"><string value="26.2.0"/></list></record><record><large id="competition" value="{low}"/></record></list>
  <list id="required_teams">{required(top, 10)}{required(low, 12)}</list>
  <list id="fixture_rules">{fixture_rule(top)}{fixture_rule(low)}{fixture_rule(cup)}</list>
  <record id="season_update_day"><integer id="day_of_month" value="10"/><string id="month" value="jan"/></record>
  <list id="season_windows">{window((19, "feb"), (3, "dec"))}</list>
  <list id="transfer_windows">{window((1, "jan"), (3, "mar"))}{window((1, "jul"), (25, "aug"))}</list>
  <list id="generated_start_date_rules"><record/></list>
  <list id="reserve_leagues"><record><record id="start_date"><integer id="day_of_month" value="19"/><string id="month" value="feb"/></record><record id="end_date"><integer id="day_of_month" value="3"/><string id="month" value="dec"/></record></record></list>
 </record>
 {comp(top, 0, 10, 4, down=(2, low))}
 {comp(low, 1, 12, 2, up=(2, top))}
 <record><string id="file_type" value="comp"/><string id="type" value="main_cup"/><large id="competition" value="{cup}"/>
  <list id="fixture_dates">{date('x', 17, 'may', 'wed').replace(' id="x"', '')}</list>
  <list id="stages"><record><string id="type" value="cup"/><list id="rounds"><record><integer id="winner_prize_money" value="0"/><integer id="loser_prize_money" value="0"/><integer id="appearance_money" value="0"/>{date('draw_date', 12, 'feb')}</record></list></record></list></record>
</list>
<list id="db_changes"/>
</record>"""
