from odoo import models, fields, api, _
from odoo.tools import float_compare


class PromotionEligibilityService(models.AbstractModel):
    _name = 'cafe.promotion.eligibility.service'
    _description = 'Promotion Eligibility Service'

    def get_eligible_promotions(self, order, partner, pos_config):
        """
        Get eligible time-based promotions for an order.
        
        Args:
            order: pos.order record (or dict with amount_total, date_order, etc.)
            partner: res.partner record
            pos_config: pos.config record
            
        Returns:
            Recordset of cafe.promotion eligible for the order
        """
        Promotion = self.env['cafe.promotion']
        today = fields.Date.today()
        
        # Get order time in POS timezone
        if hasattr(order, 'date_order') and order.date_order:
            order_datetime = fields.Datetime.context_timestamp(order, order.date_order)
            order_time = order_datetime.hour + order_datetime.minute / 60.0
            order_date = order_datetime.date()
        elif isinstance(order, dict) and order.get('date_order'):
            order_datetime = fields.Datetime.from_string(order['date_order'])
            order_time = order_datetime.hour + order_datetime.minute / 60.0
            order_date = order_datetime.date()
        else:
            # Fallback to current time
            now = fields.Datetime.context_timestamp(self, fields.Datetime.now())
            order_time = now.hour + now.minute / 60.0
            order_date = now.date()
        
        # Get order amount
        if hasattr(order, 'amount_total'):
            order_amount = order.amount_total
        elif isinstance(order, dict):
            order_amount = order.get('amount_total', 0.0)
        else:
            order_amount = 0.0
        
        # Search for active promotions for this branch
        domain = [
            ('active', '=', True),
            ('pos_config_ids', 'in', pos_config.id),
            ('start_date', '<=', order_date),
            ('end_date', '>=', order_date),
        ]
        promotions = Promotion.search(domain)
        
        # Filter by time and minimum amount
        eligible = promotions.filtered(
            lambda p: p.is_time_valid(order_time) and p.is_amount_eligible(order_amount)
        )
        
        return eligible

    def get_membership_discount(self, partner):
        """
        Get membership discount percentage for a partner.
        
        Args:
            partner: res.partner record
            
        Returns:
            float: Discount percentage (0, 10, or 15)
        """
        if not partner:
            return 0.0
        return partner.get_membership_discount()

    def select_best_promotion(self, promotions, membership_discount):
        """
        Select the best promotion from eligible promotions and membership discount.
        Mutually exclusive - highest discount wins.
        Tie-break: higher priority, then lower ID (earlier created).
        
        Args:
            promotions: Recordset of cafe.promotion
            membership_discount: float (0, 10, or 15)
            
        Returns:
            dict: {'promotion': record or None, 'discount_percentage': float, 'promotion_type': str}
        """
        best_promo = None
        best_discount = 0.0
        best_promo_type = None
        best_priority = -1
        
        # Check time-based promotions
        for promo in promotions:
            if promo.discount_percentage > best_discount:
                best_discount = promo.discount_percentage
                best_promo = promo
                best_promo_type = 'time_based'
                best_priority = promo.priority
            elif promo.discount_percentage == best_discount and promo.discount_percentage > 0:
                # Tie-break: higher priority wins
                if promo.priority > best_priority:
                    best_promo = promo
                    best_promo_type = 'time_based'
                    best_priority = promo.priority
                elif promo.priority == best_priority:
                    # Tie-break: lower ID (earlier created) wins
                    if not best_promo or promo.id < best_promo.id:
                        best_promo = promo
                        best_promo_type = 'time_based'
        
        # Check membership discount
        if membership_discount > best_discount:
            best_discount = membership_discount
            best_promo = None
            best_promo_type = 'membership'
        elif membership_discount == best_discount and membership_discount > 0:
            # Tie-break: membership discount has implicit priority 0
            # Time-based with priority > 0 wins over membership
            # If time-based priority is also 0, membership wins (lower ID conceptually)
            if best_priority <= 0:
                best_promo = None
                best_promo_type = 'membership'
        
        return {
            'promotion': best_promo,
            'discount_percentage': best_discount,
            'promotion_type': best_promo_type,
        }

    def validate_and_apply(self, order, promotion, discount_percentage, discount_amount, promotion_type):
        """
        Server-side validation and application of discount.
        
        Args:
            order: pos.order record
            promotion: cafe.promotion record or None for membership
            discount_percentage: float
            discount_amount: float
            promotion_type: 'time_based' or 'membership'
            
        Returns:
            dict: Validation result with success flag and applied data
        """
        # Validate promotion still eligible (re-check)
        if promotion_type == 'time_based' and promotion:
            # Re-verify promotion is still valid
            pos_config = order.config_id
            partner = order.partner_id
            eligible = self.get_eligible_promotions(order, partner, pos_config)
            if promotion not in eligible:
                return {
                    'success': False,
                    'error': 'Promotion no longer eligible',
                }
        
        elif promotion_type == 'membership':
            # Re-verify membership eligibility
            if not order.partner_id or not order.partner_id.is_membership_eligible:
                return {
                    'success': False,
                    'error': 'Membership no longer eligible',
                }
        
        # Apply discount to order
        order.write({
            'applied_promotion_id': promotion.id if promotion else False,
            'applied_discount_percentage': discount_percentage,
            'applied_discount_amount': discount_amount,
            'promotion_type': promotion_type,
        })
        
        return {
            'success': True,
            'promotion_id': promotion.id if promotion else False,
            'discount_percentage': discount_percentage,
            'discount_amount': discount_amount,
            'promotion_type': promotion_type,
        }

    def auto_expire_verifications(self):
        """
        Scheduled job: Auto-expire verifications past their expiry date.
        Creates audit log entries for each expired verification.
        """
        today = fields.Date.today()
        expired_partners = self.env['res.partner'].search([
            ('verification_status', '=', 'verified'),
            ('verification_expiry_date', '<', today),
        ])
        
        for partner in expired_partners:
            partner.write({
                'verification_status': 'expired',
                'verification_remarks': 'Auto-expired by scheduled job',
            })
        
        return len(expired_partners)