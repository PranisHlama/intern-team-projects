# Quickstart Guide: Cafe Promotion Verification Module

## Prerequisites

- Odoo 20 installed and running
- PostgreSQL database
- Python 3.10+

## Installation

1. Copy the `cafe_promotion_verification` folder to your Odoo addons path
2. Update Odoo apps list: **Apps > Update Apps List**
3. Search for "Cafe Promotion Verification" and click **Install**

## Configuration

### 1. Create POS Configurations (Branches)

Go to **Point of Sale > Configuration > Point of Sale** and create configurations for each branch:
- Branch A - Downtown
- Branch B - Mall

### 2. Create Time-Based Promotions

Go to **Cafe Promotions > Promotions** and create:

**Morning Coffee Deal:**
- Name: Morning Coffee Deal
- Discount Percentage: 10%
- Start Date: Today
- End Date: One year from today
- Start Time: 6:00 (6.0)
- End Time: 10:00 (10.0)
- Minimum Amount: $5.00
- POS Configurations: Select Branch A and Branch B
- Priority: 10
- Active: ✓

**Happy Hour:**
- Name: Happy Hour
- Discount Percentage: 15%
- Start Date: Today
- End Date: One year from today
- Start Time: 15:00 (15.0)
- End Time: 17:00 (17.0)
- Minimum Amount: $10.00
- POS Configurations: Select Branch A and Branch B
- Priority: 20
- Active: ✓

### 3. Set Up Verification Permissions

Go to **Settings > Users & Companies > Users** and assign the "Verify Customer" group to managers/verification officers.

### 4. Create Customer Memberships

Go to **Contacts > Contacts** and create/edit customers:

**Verified Student:**
- Name: John Student
- Membership Type: Student
- Verification Status: Verified
- Verification Date: Today
- Verification Expiry Date: One year from today
- Verification Reference: STU-2024-001

**Verified Corporate:**
- Name: Jane Corporate
- Membership Type: Corporate
- Verification Status: Verified
- Verification Date: Today
- Verification Expiry Date: One year from today
- Verification Reference: CORP-2024-001

**Pending Student:**
- Name: Bob Pending
- Membership Type: Student
- Verification Status: Pending
- Verification Reference: STU-2024-002

**Regular Customer:**
- Name: Alice Regular
- Membership Type: Regular
- Verification Status: Pending

## Validation Scenarios

### Scenario 1: Morning Coffee Deal at Branch A
1. Open POS session for **Branch A - Downtown**
2. Add items totaling > $5
3. Set system time to 09:30 (or test at 9:30 AM)
4. **Expected**: 10% discount automatically applied
5. Complete order and verify promotion on receipt

### Scenario 2: Happy Hour at Branch B
1. Open POS session for **Branch B - Mall**
2. Add items totaling > $10
3. Set system time to 16:00 (or test at 4:00 PM)
4. **Expected**: 15% discount automatically applied
5. Complete order and verify promotion on receipt

### Scenario 3: Happy Hour Not Applicable at 5 PM
1. Open POS session for any branch
2. Add items to order
3. Set system time to 17:00
4. **Expected**: No Happy Hour discount (expired at 5 PM)

### Scenario 4: Verified Student Membership Discount
1. Open POS session
2. Add items to order
3. Select customer **John Student** (Verified Student)
4. **Expected**: 10% membership discount applied
5. Verify customer widget shows "Student - Verified"

### Scenario 5: Verified Corporate Membership Discount
1. Open POS session
2. Add items to order
3. Select customer **Jane Corporate** (Verified Corporate)
4. **Expected**: 15% membership discount applied
5. Verify customer widget shows "Corporate - Verified"

### Scenario 6: Pending Student No Discount
1. Open POS session
2. Add items to order
3. Select customer **Bob Pending** (Pending Student)
4. **Expected**: No membership discount
5. Verify customer widget shows "Student - Pending"

### Scenario 7: Mutual Exclusion - Corporate Wins Over Morning
1. Open POS session at 09:30 (Morning promo active)
2. Add items to order
3. Select **Jane Corporate** (Verified Corporate, 15%)
4. **Expected**: 15% membership discount (not 10% morning)

### Scenario 8: Expired Verification No Discount
1. Create customer with Verified status but past expiry date
2. Run auto-expire scheduled job (or wait for cron)
3. Select customer in POS
4. **Expected**: No membership discount, widget shows "Expired"

### Scenario 9: Unauthorized User Cannot Change Verification
1. Log in as cashier user (without Verify Customer group)
2. Go to Contacts and try to change verification status
3. **Expected**: Fields are read-only or action blocked

### Scenario 10: Verification Audit History
1. As verification officer, change customer from Pending to Verified
2. Go to **Cafe Promotions > Verification Log**
3. **Expected**: Log entry shows customer, previous: Pending, new: Verified, officer, date

## Troubleshooting

### Promotion Not Applying
- Check promotion is **Active**
- Verify current date is within start/end date range
- Verify current time is within start/end time window
- Check order amount meets minimum amount
- Verify POS configuration is linked to promotion

### Membership Discount Not Applying
- Check customer has membership_type = Student or Corporate
- Check verification_status = Verified
- Check verification_expiry_date is not in the past (or not set)
- Run auto-expire scheduled job if needed

### POS Widget Not Showing
- Verify assets are loaded (check browser console for errors)
- Check module is installed and POS session refreshed
- Verify user has pos.group_pos_user group

## Scheduled Jobs

The module includes a daily cron job to auto-expire verifications:
- **Technical Name**: `cafe_promotion_verification.auto_expire_verifications`
- **Frequency**: Daily
- **Action**: Updates expired verifications to "Expired" status and creates audit log

## Uninstall

To uninstall:
1. Go to **Apps**
2. Search for "Cafe Promotion Verification"
3. Click **Uninstall**

Note: This will remove all promotion and verification data. Export data first if needed.