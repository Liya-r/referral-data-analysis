"""
Referral Program Data Analysis
This script processes referral data to determine which referral rewards 
are valid or invalid based on business rules.
"""

import pandas as pd
from datetime import datetime

# ============================================================
# STEP 1: DATA LOADING
# ============================================================
print("=" * 60)
print("STARTING REFERRAL DATA ANALYSIS")
print("=" * 60)

print("\nLoading data files...")

try:
    # Load all CSV files
    referrals = pd.read_csv('user_referrals.csv')
    user_logs = pd.read_csv('user_logs.csv')
    user_referral_logs = pd.read_csv('user_referral_logs.csv')
    paid_transactions = pd.read_csv('paid_transactions.csv')
    referral_rewards = pd.read_csv('referral_rewards.csv')
    user_referral_statuses = pd.read_csv('user_referral_statuses.csv')
    lead_logs = pd.read_csv('lead_log.csv')
    
    print("All files loaded successfully!")
    print(f"   - user_referrals: {len(referrals)} rows")
    print(f"   - user_logs: {len(user_logs)} rows")
    print(f"   - user_referral_logs: {len(user_referral_logs)} rows")
    print(f"   - paid_transactions: {len(paid_transactions)} rows")
    print(f"   - referral_rewards: {len(referral_rewards)} rows")
    print(f"   - user_referral_statuses: {len(user_referral_statuses)} rows")
    print(f"   - lead_logs: {len(lead_logs)} rows")

except FileNotFoundError as e:
    print(f"ERROR: File not found - {e}")
    print("Make sure all CSV files are in the same folder as this script.")
    exit()
except Exception as e:
    print(f"ERROR loading files: {e}")
    exit()

# ============================================================
# STEP 2: DATA CLEANING
# ============================================================
print("\nCleaning data...")

# Convert date columns to datetime
try:
    referrals['referral_at'] = pd.to_datetime(referrals['referral_at'], errors='coerce')
    paid_transactions['transaction_at'] = pd.to_datetime(paid_transactions['transaction_at'], errors='coerce')
    user_logs['membership_expired_date'] = pd.to_datetime(user_logs['membership_expired_date'], errors='coerce')
    user_referral_statuses['created_at'] = pd.to_datetime(user_referral_statuses['created_at'], errors='coerce')
    referral_rewards['created_at'] = pd.to_datetime(referral_rewards['created_at'], errors='coerce')
    user_referral_logs['created_at'] = pd.to_datetime(user_referral_logs['created_at'], errors='coerce')
    lead_logs['created_at'] = pd.to_datetime(lead_logs['created_at'], errors='coerce')
    print("Date columns converted successfully!")
except Exception as e:
    print(f"Warning: Some date conversions failed - {e}")

# Check for missing values and handle them
print("\nChecking for missing values...")

def report_missing(df, name):
    missing = df.isnull().sum()
    missing = missing[missing > 0]
    if len(missing) > 0:
        print(f"   {name} has missing values in: {list(missing.index)}")
    return missing

report_missing(referrals, "user_referrals")
report_missing(user_logs, "user_logs")
report_missing(user_referral_logs, "user_referral_logs")
report_missing(paid_transactions, "paid_transactions")
report_missing(referral_rewards, "referral_rewards")
report_missing(user_referral_statuses, "user_referral_statuses")
report_missing(lead_logs, "lead_logs")

# Fill missing values
referrals['referral_reward_id'] = referrals['referral_reward_id'].fillna(0)
referrals['transaction_id'] = referrals['transaction_id'].fillna('')
referrals['referee_id'] = referrals['referee_id'].fillna('')
referrals['referee_name'] = referrals['referee_name'].fillna('Unknown')
referrals['referee_phone'] = referrals['referee_phone'].fillna('Unknown')
paid_transactions['transaction_status'] = paid_transactions['transaction_status'].fillna('UNKNOWN')
paid_transactions['transaction_type'] = paid_transactions['transaction_type'].fillna('UNKNOWN')

# FIX: Force reward_value to be numeric
referral_rewards['reward_value'] = pd.to_numeric(referral_rewards['reward_value'], errors='coerce').fillna(0)

print("Missing values handled!")

# ============================================================
# STEP 3: DATA PROCESSING - MERGE TABLES
# ============================================================
print("\nMerging tables...")

merged_df = referrals.copy()

# Merge 1: Get referrer information from user_logs
merged_df = merged_df.merge(
    user_logs,
    left_on='referrer_id',
    right_on='user_id',
    how='left',
    suffixes=('', '_referrer')
)

# Merge 2: Get referee information from user_logs
merged_df = merged_df.merge(
    user_logs,
    left_on='referee_id',
    right_on='user_id',
    how='left',
    suffixes=('', '_referee')
)

# Merge 3: Get transaction details
merged_df = merged_df.merge(
    paid_transactions,
    left_on='transaction_id',
    right_on='transaction_id',
    how='left',
    suffixes=('', '_trans')
)

# Merge 4: Get reward details
merged_df = merged_df.merge(
    referral_rewards,
    left_on='referral_reward_id',
    right_on='id',
    how='left',
    suffixes=('', '_reward')
)

# Merge 5: Get referral status
merged_df = merged_df.merge(
    user_referral_statuses,
    left_on='user_referral_status_id',
    right_on='id',
    how='left',
    suffixes=('', '_status')
)

# Merge 6: Get additional referral logs
merged_df = merged_df.merge(
    user_referral_logs,
    left_on='referral_id',
    right_on='user_referral_id',
    how='left',
    suffixes=('', '_log')
)

print(f"Tables merged! Result has {len(merged_df)} rows")
merged_df = merged_df.dropna(how='all')
print(f"   After removing empty rows: {len(merged_df)} rows")

# ============================================================
# STEP 4: STRING ADJUSTMENT
# ============================================================
print("\nApplying string formatting...")

def initcap(s):
    if pd.isna(s) or not isinstance(s, str):
        return s
    return ' '.join(word.capitalize() for word in s.split())

if 'name' in merged_df.columns:
    merged_df['name'] = merged_df['name'].apply(initcap)
if 'name_referrer' in merged_df.columns:
    merged_df['name_referrer'] = merged_df['name_referrer'].apply(initcap)
if 'name_referee' in merged_df.columns:
    merged_df['name_referee'] = merged_df['name_referee'].apply(initcap)
if 'referee_name' in merged_df.columns:
    merged_df['referee_name'] = merged_df['referee_name'].apply(initcap)

print("String formatting applied!")

# ============================================================
# STEP 5: SOURCE CATEGORY
# ============================================================
print("\nDetermining referral source categories...")

def get_source_category(source):
    if pd.isna(source):
        return 'Unknown'
    source_lower = str(source).lower()
    if 'user sign up' in source_lower or 'sign up' in source_lower:
        return 'Online'
    elif 'draft transaction' in source_lower or 'draft' in source_lower:
        return 'In-App'
    elif 'lead' in source_lower:
        return 'Offline'
    else:
        return 'Other'

if 'referral_source' in merged_df.columns:
    merged_df['referral_source_category'] = merged_df['referral_source'].apply(get_source_category)
    print("Source categories determined!")

# ============================================================
# STEP 6: BUSINESS LOGIC
# ============================================================
print("\nApplying business logic to determine valid/invalid rewards...")

# Make sure reward_value is numeric
merged_df['reward_value'] = pd.to_numeric(merged_df['reward_value'], errors='coerce').fillna(0)

merged_df['is_business_logic_valid'] = False

# CONDITION 1: VALID REWARD
condition1_valid = (
    (merged_df['reward_value'] > 0) &
    (merged_df['description'] == 'Berhasil') &
    (merged_df['transaction_id'].notna()) & (merged_df['transaction_id'] != '') &
    (merged_df['transaction_status'] == 'PAID') &
    (merged_df['transaction_type'] == 'NEW') &
    (merged_df['transaction_at'] > merged_df['referral_at']) &
    (merged_df['transaction_at'].dt.month == merged_df['referral_at'].dt.month) &
    (merged_df['membership_expired_date'].isna() | (merged_df['membership_expired_date'] > datetime.now())) &
    (merged_df['is_deleted'] == False) &
    (merged_df['is_reward_granted'] == True)
)

# CONDITION 2: VALID REWARD (Pending or Failed with no reward)
condition2_valid = (
    (merged_df['description'].isin(['Menunggu', 'Tidak Berhasil'])) &
    (merged_df['reward_value'] == 0)
)

merged_df['is_business_logic_valid'] = condition1_valid | condition2_valid

# INVALID CONDITIONS
invalid_cond1 = (merged_df['reward_value'] > 0) & (merged_df['description'] != 'Berhasil')
invalid_cond2 = (merged_df['reward_value'] > 0) & (merged_df['transaction_id'].isna() | (merged_df['transaction_id'] == ''))
invalid_cond3 = (merged_df['reward_value'] == 0) & (merged_df['transaction_id'].notna()) & (merged_df['transaction_id'] != '')
invalid_cond4 = (merged_df['description'] == 'Berhasil') & (merged_df['reward_value'] == 0)
invalid_cond5 = (merged_df['transaction_at'] < merged_df['referral_at'])

merged_df['is_invalid'] = invalid_cond1 | invalid_cond2 | invalid_cond3 | invalid_cond4 | invalid_cond5

print("Business logic applied successfully!")
print(f"   Valid referrals: {merged_df['is_business_logic_valid'].sum()}")
print(f"   Invalid referrals: {merged_df['is_invalid'].sum()}")

# ============================================================
# STEP 7: CREATE FINAL REPORT
# ============================================================
print("\nCreating final report...")

final_columns = [
    'referral_id',
    'referral_source',
    'referral_source_category',
    'referral_at',
    'referrer_id',
    'name_referrer',
    'phone_number_referrer',
    'homeclub_referrer',
    'referee_id',
    'referee_name',
    'referee_phone',
    'description',
    'reward_value',
    'transaction_id',
    'is_business_logic_valid'
]

existing_columns = [col for col in final_columns if col in merged_df.columns]
final_report = merged_df[existing_columns]
final_report = final_report.drop_duplicates()

print(f"   Report has {len(final_report)} rows")

# ============================================================
# STEP 8: SAVE OUTPUTS
# ============================================================
print("\nSaving outputs...")

final_report.to_csv('final_report.csv', index=False)
print("   final_report.csv saved!")

# ============================================================
# STEP 9: DATA PROFILING
# ============================================================
print("\nGenerating Data Profiling Report...")

def profile_table(df, name):
    print(f"\n{'='*50}")
    print(f"TABLE: {name}")
    print(f"{'='*50}")
    print(f"Total Rows: {len(df)}")
    print(f"Total Columns: {len(df.columns)}")
    print(f"\n--- NULL COUNT PER COLUMN ---")
    null_counts = df.isnull().sum()
    for col in df.columns:
        null_count = null_counts[col]
        null_pct = (null_count / len(df)) * 100
        print(f"   {col}: {null_count} nulls ({null_pct:.1f}%)")
    print(f"\n--- DISTINCT VALUE COUNT PER COLUMN ---")
    for col in df.columns:
        unique_count = df[col].nunique()
        print(f"   {col}: {unique_count} unique values")

tables = {
    'user_referrals': referrals,
    'user_logs': user_logs,
    'user_referral_logs': user_referral_logs,
    'paid_transactions': paid_transactions,
    'referral_rewards': referral_rewards,
    'user_referral_statuses': user_referral_statuses,
    'lead_logs': lead_logs
}

for name, df in tables.items():
    profile_table(df, name)

print("\n" + "="*60)
print("ANALYSIS COMPLETE!")
print("="*60)
print("\nOutput files created:")
print("   - final_report.csv (Main report)")
print("\nSummary:")
print(f"   Total referrals processed: {len(referrals)}")
print(f"   Valid referrals: {merged_df['is_business_logic_valid'].sum()}")
print(f"   Invalid referrals: {merged_df['is_invalid'].sum()}")
print(f"   Final report rows: {len(final_report)}")
print("\nDone!")