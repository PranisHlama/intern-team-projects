/**
 * Promotion Display Widget
 * Shows applied promotion and discount in POS order screen
 */
import { Component, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { posbus } from "@point_of_sale/utils/pos_bus";

export class PromotionDisplayWidget extends Component {
    setup() {
        this.state = useState({
            promotionData: null,
        });

        posbus.on("promotion-updated", this, this.onPromotionUpdated);
        posbus.on("order-changed", this, this.onOrderChanged);
    }

    onPromotionUpdated(promotionData) {
        this.state.promotionData = promotionData;
    }

    onOrderChanged(order) {
        if (order && order.promotionData) {
            this.state.promotionData = order.promotionData;
        } else if (!order) {
            this.state.promotionData = null;
        }
    }

    hasPromotion() {
        return this.state.promotionData && this.state.promotionData.best_discount > 0;
    }

    getPromotionName() {
        if (!this.hasPromotion()) return "";
        const data = this.state.promotionData;
        if (data.promotion_type === "membership") {
            return "Membership Discount";
        }
        return data.best_promotion?.name || "Promotion";
    }

    getDiscountPercentage() {
        if (!this.hasPromotion()) return 0;
        return this.state.promotionData.best_discount;
    }

    getDiscountAmount() {
        if (!this.hasPromotion()) return 0;
        // This would be calculated from order total * discount %
        // For display, we show the percentage
        return 0;
    }

    getPromotionTypeLabel() {
        if (!this.hasPromotion()) return "";
        const type = this.state.promotionData.promotion_type;
        return type === "time_based" ? "Time-Based" : "Membership";
    }
}

PromotionDisplayWidget.template = "cafe_promotion_verification.PromotionDisplayWidget";

registry.category("pos").add("promotion_display_widget", {
    Component: PromotionDisplayWidget,
    condition: (env) => env.services.pos.config?.iface_cashdrawer !== undefined,
});