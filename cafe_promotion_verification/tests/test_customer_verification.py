from odoo.tests import TransactionCase, tagged
from odoo.exceptions import ValidationError, AccessError
from datetime import date, timedelta


@tagged('post_install', '-at_install')
class TestCustomerVerification(TransactionCase):
    def setUp(self):
        super().setUp()
        self.Partner = self.env['res.partner']
        self.VerificationLog = self.env['cafe.customer.verification.log']
        
        self.today = date.today()
        self.next_year = self.today + timedelta(days=365)
        self.last_year = self.today - timedelta(days=365)
        
        # Create test users
        self.verification_officer = self.env['res.users'].create({
            'name': 'Verification Officer',
            'login': 'verification_officer',
            'groups_id': [(6, 0, [self.env.ref('cafe_promotion_verification.group_verify_customer').id])],
        })
        self.cashier = self.env['res.users'].create({
            'name': 'Cashier User',
            'login': 'cashier_user',
            'groups_id': [(6, 0, [self.env.ref('point_of_sale.group_pos_user').id])],
        })

    def test_create_customer_with_membership(self):
        """Test creating customer with membership type."""
        student = self.Partner.create({
            'name': 'Test Student',
            'membership_type': 'student',
            'verification_status': 'verified',
            'verification_date': self.today,
            'verification_expiry_date': self.next_year,
            'verification_reference': 'STU-TEST-001',
        })
        
        self.assertEqual(student.membership_type, 'student')
        self.assertEqual(student.verification_status, 'verified')
        self.assertTrue(student.is_membership_eligible)

    def test_membership_eligible_student_verified(self):
        """Test verified student is eligible for 10% discount."""
        student = self.Partner.create({
            'name': 'Eligible Student',
            'membership_type': 'student',
            'verification_status': 'verified',
            'verification_date': self.today,
            'verification_expiry_date': self.next_year,
        })
        
        self.assertTrue(student.is_membership_eligible)
        self.assertEqual(student.get_membership_discount(), 10.0)

    def test_membership_eligible_corporate_verified(self):
        """Test verified corporate is eligible for 15% discount."""
        corporate = self.Partner.create({
            'name': 'Eligible Corporate',
            'membership_type': 'corporate',
            'verification_status': 'verified',
            'verification_date': self.today,
            'verification_expiry_date': self.next_year,
        })
        
        self.assertTrue(corporate.is_membership_eligible)
        self.assertEqual(corporate.get_membership_discount(), 15.0)

    def test_membership_not_eligible_regular(self):
        """Test regular customer not eligible."""
        regular = self.Partner.create({
            'name': 'Regular Customer',
            'membership_type': 'regular',
            'verification_status': 'verified',
            'verification_date': self.today,
            'verification_expiry_date': self.next_year,
        })
        
        self.assertFalse(regular.is_membership_eligible)
        self.assertEqual(regular.get_membership_discount(), 0.0)

    def test_membership_not_eligible_pending(self):
        """Test pending verification not eligible."""
        pending = self.Partner.create({
            'name': 'Pending Student',
            'membership_type': 'student',
            'verification_status': 'pending',
            'verification_date': self.today,
            'verification_expiry_date': self.next_year,
        })
        
        self.assertFalse(pending.is_membership_eligible)
        self.assertEqual(pending.get_membership_discount(), 0.0)

    def test_membership_not_eligible_rejected(self):
        """Test rejected verification not eligible."""
        rejected = self.Partner.create({
            'name': 'Rejected Student',
            'membership_type': 'student',
            'verification_status': 'rejected',
            'verification_date': self.today,
            'verification_expiry_date': self.next_year,
        })
        
        self.assertFalse(rejected.is_membership_eligible)
        self.assertEqual(rejected.get_membership_discount(), 0.0)

    def test_membership_not_eligible_expired(self):
        """Test expired verification not eligible."""
        expired = self.Partner.create({
            'name': 'Expired Student',
            'membership_type': 'student',
            'verification_status': 'verified',
            'verification_date': self.last_year,
            'verification_expiry_date': self.last_year + timedelta(days=10),
        })
        
        self.assertFalse(expired.is_membership_eligible)
        self.assertEqual(expired.get_membership_discount(), 0.0)

    def test_verification_date_constraint(self):
        """Test verification_expiry_date >= verification_date."""
        with self.assertRaises(ValidationError):
            self.Partner.create({
                'name': 'Invalid Dates',
                'membership_type': 'student',
                'verification_status': 'verified',
                'verification_date': self.next_year,
                'verification_expiry_date': self.today,
            })

    def test_verification_reference_unique(self):
        """Test verification reference must be unique."""
        self.Partner.create({
            'name': 'First Customer',
            'verification_reference': 'UNIQUE-REF-001',
        })
        
        with self.assertRaises(ValidationError):
            self.Partner.create({
                'name': 'Second Customer',
                'verification_reference': 'UNIQUE-REF-001',
            })

    def test_verification_status_change_creates_log(self):
        """Test verification status change creates audit log."""
        customer = self.Partner.create({
            'name': 'Log Test Customer',
            'membership_type': 'student',
            'verification_status': 'pending',
        })
        
        # Change status to verified
        customer.write({
            'verification_status': 'verified',
            'verification_date': self.today,
            'verification_expiry_date': self.next_year,
        })
        
        logs = self.VerificationLog.search([('partner_id', '=', customer.id)])
        self.assertEqual(len(logs), 1)
        self.assertEqual(logs.previous_status, 'pending')
        self.assertEqual(logs.new_status, 'verified')
        self.assertEqual(logs.verified_by, self.env.user)

    def test_verification_log_auto_expire(self):
        """Test auto-expire creates audit log."""
        customer = self.Partner.create({
            'name': 'Auto Expire Customer',
            'membership_type': 'student',
            'verification_status': 'verified',
            'verification_date': self.last_year,
            'verification_expiry_date': self.last_year + timedelta(days=10),
        })
        
        # Run auto-expire
        expired_count = self.env['cafe.promotion.eligibility.service'].auto_expire_verifications()
        
        customer.refresh()
        self.assertEqual(customer.verification_status, 'expired')
        
        logs = self.VerificationLog.search([('partner_id', '=', customer.id)])
        self.assertEqual(len(logs), 1)
        self.assertEqual(logs.previous_status, 'verified')
        self.assertEqual(logs.new_status, 'expired')

    def test_unauthorized_user_cannot_write_verification_fields(self):
        """Test cashier without permission cannot change verification status."""
        customer = self.Partner.with_user(self.cashier).create({
            'name': 'Test Customer',
            'membership_type': 'student',
            'verification_status': 'pending',
        })
        
        # Try to change verification status as cashier
        with self.assertRaises(AccessError):
            customer.with_user(self.cashier).write({
                'verification_status': 'verified',
            })

    def test_authorized_user_can_write_verification_fields(self):
        """Test verification officer can change verification status."""
        customer = self.Partner.with_user(self.verification_officer).create({
            'name': 'Test Customer',
            'membership_type': 'student',
            'verification_status': 'pending',
        })
        
        # Change status as verification officer
        customer.with_user(self.verification_officer).write({
            'verification_status': 'verified',
            'verification_date': self.today,
            'verification_expiry_date': self.next_year,
        })
        
        self.assertEqual(customer.verification_status, 'verified')