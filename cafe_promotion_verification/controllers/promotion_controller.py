from odoo import http
from odoo.http import request
import json


class PromotionController(http.Controller):
    @http.route('/cafe/promotion/evaluate', type='json', auth='user', methods=['POST'], csrf=False)
    def evaluate_promotion(self, order, partner_id, pos_config_id):
        """
        Evaluate eligible promotions for a POS order.
        
        Args:
            order: dict with amount_total, date_order
            partner_id: int (res.partner ID)
            pos_config_id: int (pos.config ID)
            
        Returns:
            dict with promotions, membership_discount, best_promotion, best_discount, promotion_type
        """
        env = request.env
        Promotion = env['cafe.promotion']
        Partner = env['res.partner']
        PosConfig = env['pos.config']
        
        pos_config = PosConfig.browse(pos_config_id)
        partner = Partner.browse(partner_id) if partner_id else env['res.partner']
        
        # Parse order date
        from odoo.fields import Datetime
        order_date = Datetime.from_string(order.get('date_order', Datetime.now()))
        order_time = order_date.hour + order_date.minute / 60.0
        order_date_obj = order_date.date()
        order_amount = order.get('amount_total', 0.0)
        
        # Get eligible time-based promotions
        domain = [
            ('active', '=', True),
            ('pos_config_ids', 'in', pos_config.id),
            ('start_date', '<=', order_date_obj),
            ('end_date', '>=', order_date_obj),
        ]
        promotions = Promotion.search(domain)
        
        eligible_promotions = promotions.filtered(
            lambda p: p.start_time <= order_time < p.end_time and p.minimum_amount <= order_amount
        )
        
        # Get membership discount
        membership_discount = 0.0
        if partner and partner.id:
            membership_discount = partner.get_membership_discount()
        
        # Select best promotion (mutually exclusive, highest discount wins)
        best_promo = None
        best_discount = 0.0
        best_promo_type = None
        best_priority = -1
        
        for promo in eligible_promotions:
            if promo.discount_percentage > best_discount:
                best_discount = promo.discount_percentage
                best_promo = promo
                best_promo_type = 'time_based'
                best_priority = promo.priority
            elif promo.discount_percentage == best_discount and promo.discount_percentage > 0:
                if promo.priority > best_priority:
                    best_promo = promo
                    best_promo_type = 'time_based'
                    best_priority = promo.priority
                elif promo.priority == best_priority:
                    if not best_promo or promo.id < best_promo.id:
                        best_promo = promo
                        best_promo_type = 'time_based'
        
        # Check membership discount
        if membership_discount > best_discount:
            best_discount = membership_discount
            best_promo = None
            best_promo_type = 'membership'
        elif membership_discount == best_discount and membership_discount > 0:
            if best_priority <= 0:
                best_promo = None
                best_promo_type = 'membership'
        
        # Calculate discount amount
        discount_amount = order_amount * (best_discount / 100.0) if best_discount > 0 else 0.0
        
        return {
            'promotions': [{
                'id': p.id,
                'name': p.name,
                'discount_percentage': p.discount_percentage,
                'priority': p.priority,
            } for p in eligible_promotions],
            'membership_discount': membership_discount,
            'best_promotion': {
                'id': best_promo.id,
                'name': best_promo.name,
                'discount_percentage': best_promo.discount_percentage,
            } if best_promo else None,
            'best_discount': best_discount,
            'promotion_type': best_promo_type,
            'discount_amount': discount_amount,
        }

    @http.route('/cafe/promotion/apply', type='json', auth='user', methods=['POST'], csrf=False)
    def apply_promotion(self, order, promotion_id, discount_percentage, discount_amount, promotion_type):
        """
        Apply promotion to order (server-side validation).
        
        Args:
            order: dict with id, amount_total, discount_amount
            promotion_id: int or False
            discount_percentage: float
            discount_amount: float
            promotion_type: 'time_based' or 'membership'
            
        Returns:
            dict with success flag and applied data
        """
        env = request.env
        PosOrder = env['pos.order']
        
        order_id = order.get('id')
        if not order_id:
            return {'success': False, 'error': 'Order ID required'}
        
        pos_order = PosOrder.browse(order_id)
        if not pos_order.exists():
            return {'success': False, 'error': 'Order not found'}
        
        # Re-validate promotion eligibility
        if promotion_type == 'time_based' and promotion_id:
            promotion = env['cafe.promotion'].browse(promotion_id)
            if not promotion.exists():
                return {'success': False, 'error': 'Promotion not found'}
            
            # Check if promotion is still eligible
            order_date = pos_order.date_order
            order_time = order_date.hour + order_date.minute / 60.0
            order_date_obj = order_date.date()
            order_amount = pos_order.amount_total
            
            if not (promotion.active and
                    promotion.start_date <= order_date_obj and
                    promotion.end_date >= order_date_obj and
                    promotion.start_time <= order_time < promotion.end_time and
                    promotion.minimum_amount <= order_amount and
                    pos_order.config_id.id in promotion.pos_config_ids.ids):
                return {'success': False, 'error': 'Promotion no longer eligible'}
        
        elif promotion_type == 'membership':
            partner = pos_order.partner_id
            if not partner or not partner.is_membership_eligible:
                return {'success': False, 'error': 'Membership no longer eligible'}
        
        # Apply discount to order
        pos_order.write({
            'applied_promotion_id': promotion_id if promotion_type == 'time_based' else False,
            'applied_discount_percentage': discount_percentage,
            'applied_discount_amount': discount_amount,
            'promotion_type': promotion_type,
        })
        
        return {
            'success': True,
            'promotion_id': promotion_id if promotion_type == 'time_based' else False,
            'discount_percentage': discount_percentage,
            'discount_amount': discount_amount,
            'promotion_type': promotion_type,
        }

    @http.route('/cafe/verification/get', type='json', auth='user', methods=['POST'], csrf=False)
    def get_verification(self, partner_id):
        """
        Get customer verification data for POS display.
        
        Args:
            partner_id: int (res.partner ID)
            
        Returns:
            dict with verification data
        """
        env = request.env
        partner = env['res.partner'].browse(partner_id)
        
        if not partner.exists():
            return None
        
        return {
            'id': partner.id,
            'name': partner.name,
            'membership_type': partner.membership_type,
            'verification_status': partner.verification_status,
            'verification_date': partner.verification_date,
            'verification_expiry_date': partner.verification_expiry_date,
            'verification_reference': partner.verification_reference,
            'verified_by': partner.verified_by.id if partner.verified_by else False,
            'is_membership_eligible': partner.is_membership_eligible,
        }