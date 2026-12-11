/**
 * POS Promotion Service
 * Handles promotion eligibility evaluation and application in the POS
 */
import { registry } from "@web/core/registry";
import { rpc } from "@web/core/network/rpc";
import { posbus } from "@point_of_sale/utils/pos_bus";

export const posPromotionService = {
    dependencies: ["rpc", "orm", "pos.config"],
    async start(env, { rpc, orm, posConfig }) {
        const service = {
            /**
             * Evaluate eligible promotions for current order
             * @param {Object} order - Current POS order
             * @param {Object} partner - Selected customer (optional)
             * @returns {Promise<Object>} Eligible promotions and best discount
             */
            async evaluatePromotions(order, partner) {
                const config = posConfig.config;
                const orderData = {
                    amount_total: order.get_total_with_tax(),
                    date_order: order.creation_date || new Date().toISOString(),
                };
                const partnerId = partner?.id || false;

                try {
                    const result = await rpc("/cafe/promotion/evaluate", {
                        order: orderData,
                        partner_id: partnerId,
                        pos_config_id: config.id,
                    });
                    return result;
                } catch (error) {
                    console.error("Promotion evaluation failed:", error);
                    return {
                        promotions: [],
                        membership_discount: 0,
                        best_promotion: null,
                        best_discount: 0,
                        promotion_type: null,
                    };
                }
            },

            /**
             * Apply the best promotion to the order
             * @param {Object} order - Current POS order
             * @param {Object} promotionData - Best promotion data from evaluatePromotions
             * @returns {Promise<Object>} Application result
             */
            async applyPromotion(order, promotionData) {
                if (!promotionData || promotionData.best_discount <= 0) {
                    return { success: false, error: "No eligible promotion" };
                }

                const orderData = {
                    id: order.id,
                    amount_total: order.get_total_with_tax(),
                    discount_amount: order.get_total_with_tax() * (promotionData.best_discount / 100),
                };

                try {
                    const result = await rpc("/cafe/promotion/apply", {
                        order: orderData,
                        promotion_id: promotionData.best_promotion?.id || false,
                        discount_percentage: promotionData.best_discount,
                        discount_amount: orderData.discount_amount,
                        promotion_type: promotionData.promotion_type,
                    });
                    return result;
                } catch (error) {
                    console.error("Promotion application failed:", error);
                    return { success: false, error: error.message };
                }
            },

            /**
             * Get customer verification data for POS display
             * @param {number} partnerId - Customer ID
             * @returns {Promise<Object>} Verification data
             */
            async getCustomerVerification(partnerId) {
                if (!partnerId) return null;
                try {
                    return await rpc("/cafe/verification/get", { partner_id: partnerId });
                } catch (error) {
                    console.error("Failed to get customer verification:", error);
                    return null;
                }
            },
        };

        // Listen for order changes to trigger re-evaluation
        posbus.on("order-changed", null, async (order) => {
            if (order) {
                const partner = order.get_partner();
                const result = await service.evaluatePromotions(order, partner);
                order.promotionData = result;
                
                // Notify UI components
                posbus.trigger("promotion-updated", result);
            }
        });

        // Listen for customer selection
        posbus.on("customer-changed", null, async (order) => {
            if (order) {
                const partner = order.get_partner();
                const verification = partner ? await service.getCustomerVerification(partner.id) : null;
                if (verification) {
                    order.verificationData = verification;
                    posbus.trigger("verification-updated", verification);
                }
            }
        });

        return service;
    },
};

registry.category("services").add("pos_promotion", posPromotionService);