"""Member 4: preliminary descriptive analysis. Run with the cleaned workbook locally."""
from pathlib import Path
from collections import Counter
import argparse
import pandas as pd
import matplotlib.pyplot as plt

BASE = Path(__file__).resolve().parent
NAMES = ['timestamp','consent','aau_student','year','aware','awareness_source','service_knowledge','used','nonuse_reasons','future_use','frequency','purpose','navigation','clarity','sufficiency','submitted','received','response_time','followup','suggestion']

def analyze(df):
    if len(df.columns) != len(NAMES):
        raise ValueError('Expected the 20 original questionnaire columns in their original order.')
    df = df.copy(); df.columns = NAMES
    eligible = df[df.consent.eq('Yes') & df.aau_student.eq('Yes')]
    users = eligible[eligible.used.eq('Yes')]; nonusers = eligible[eligible.used.eq('No')]
    submitters = users[users.submitted.eq('Yes')]; responders = submitters[submitters.received.eq('Yes')]
    results = []
    def tab(group, col, label):
        counts = group[col].dropna().value_counts()
        total = int(counts.sum())
        for option, count in counts.items():
            results.append([label, str(option), int(count), total, round(100*count/total, 2), len(group)-total])
        return counts
    tabs = [('year',eligible,'Year of study'),('aware',eligible,'Prior awareness'),('awareness_source',eligible[eligible.aware.eq('Yes')],'Awareness source'),('service_knowledge',eligible,'Knowledge of services'),('used',eligible,'Prior use'),('future_use',nonusers,'Future willingness'),('frequency',users,'Usage frequency'),('purpose',users,'Purpose of use'),('navigation',users,'Ease of navigation'),('clarity',users,'Information clarity (rating)'),('sufficiency',users,'Information sufficiency (rating)'),('submitted',users,'Request submission'),('received',submitters,'Response received'),('response_time',responders,'Response time (received response only)'),('followup',submitters,'Follow-up (rating)')]
    counts = {col:tab(g,col,label) for col,g,label in tabs}
    reasons = nonusers.nonuse_reasons.dropna().astype(str).str.strip(); reasons = reasons[reasons.ne('')]
    reason_counts = Counter(option.strip() for answer in reasons for option in set(answer.split(', ')) if option.strip())
    for option,count in reason_counts.most_common():
        results.append(['Reasons for non-use (multiple choice)',option,count,len(reasons),round(100*count/len(reasons),2),len(nonusers)-len(reasons)])
    table = pd.DataFrame(results,columns=['question','response','count','valid_n','percent','missing_n'])
    table.to_csv(BASE/'results'/'frequencies.csv',index=False)
    pd.crosstab(eligible.aware,eligible.used,margins=True).to_csv(BASE/'results'/'awareness_vs_usage.csv')
    ratings=[]
    for group,col in [(users,'clarity'),(users,'sufficiency'),(submitters,'followup')]:
        x=pd.to_numeric(group[col],errors='coerce').dropna()
        ratings.append([col,len(x),round(x.mean(),2)])
    pd.DataFrame(ratings,columns=['item','valid_n','mean']).to_csv(BASE/'results'/'rating_summary.csv',index=False)
    audit = {'submitted_responses':len(df),'eligible':len(eligible),'excluded':len(df)-len(eligible),'users':len(users),'nonusers':len(nonusers),'request_submitters':len(submitters),'response_recipients':len(responders),'nonusers_with_reason':len(reasons),'nonusers_missing_reason':len(nonusers)-len(reasons),'open_ended_nonblank':int(eligible.suggestion.fillna('').astype(str).str.strip().ne('').sum()),'aware_nonusers_selecting_unaware':int(nonusers[nonusers.aware.eq('Yes')].nonuse_reasons.fillna('').str.contains('not aware of its existence',case=False).sum()),'non_submitter_users_with_response_answer':int(users[users.submitted.eq('No')].received.notna().sum()),'submitters_without_response_rating_time':int(submitters[submitters.received.eq('No')].response_time.notna().sum())}
    pd.Series(audit,name='count').rename_axis('check').to_csv(BASE/'results'/'data_checks.csv')
    def plot(series,title,filename):
        fig,ax=plt.subplots(figsize=(7, max(2.8,0.55*len(series)+1.5)))
        series=series.sort_values(); bars=ax.barh([str(x).rstrip('.') for x in series.index],series.values,color='#356b91')
        ax.bar_label(bars,padding=4); ax.set_xlim(0,max(series.max()*1.18,1)); ax.set_xlabel('Number of respondents'); ax.set_title(title,loc='left',fontweight='bold'); ax.spines[['top','right']].set_visible(False)
        fig.tight_layout(); fig.savefig(BASE/'figures'/filename,dpi=150,bbox_inches='tight'); plt.close(fig)
    for col,title in [('year','Year of study (n=48)'),('aware','Prior awareness (n=48)'),('used','Prior Help Desk use (n=48)'),('future_use','Willingness to use (n=44)'),('navigation','Ease of navigation (n=4)'),('received','Response received (n=3)')]:
        plot(counts[col],title.split(' (n=')[0]+f' (n={int(counts[col].sum())})',col+'.png')
    plot(pd.Series(reason_counts),'Reasons for non-use (multiple responses; n='+str(len(reasons))+')','nonuse_reasons.png')
    return table, audit

if __name__ == '__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('input',nargs='?',default=str(BASE/'private_data'/'cleaned.xlsx')); args=parser.parse_args()
    path=Path(args.input)
    # Original_50 retains the full sample and allows eligibility to be audited.
    df=pd.read_csv(path) if path.suffix.lower()=='.csv' else pd.read_excel(path,sheet_name='Original_50')
    (BASE/'results').mkdir(exist_ok=True); (BASE/'figures').mkdir(exist_ok=True)
    table,audit=analyze(df); print(pd.Series(audit).to_string()); print('Saved aggregate tables and figures.')
