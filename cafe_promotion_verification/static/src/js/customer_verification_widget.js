/**
 * Customer Verification Widget
 * Displays customer membership type and verification status in POS
 */
import { Component, onWillStart, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { posbus } from "@point_of_sale/utils/pos_bus";

export class CustomerVerificationWidget extends Component {
    setup() {
        this.state = useState({
            verificationData: null,
            canVerify: false,
        });
        this.pos = useService("pos");
        this.orm = useService("orm");
        this.rpc = useService("rpc");

        onWillStart(async () => {
            await this.checkVerificationPermission();
            posbus.on("verification-updated", this, this.onVerificationUpdated);
            posbus.on("customer-changed", this, this.onCustomerChanged);
        });
    }

    async checkVerificationPermission() {
        try {
            const user = this.pos.user;
            const hasGroup = user.groups_id?.includes("cafe_promotion_verification.group_verify_customer");
            this.state.canVerify = hasGroup || user.is_admin;
        } catch (error) {
            console.error("Failed to check verification permission:", error);
            this.state.canVerify = false;
        }
    }

    async onCustomerChanged(order) {
        if (order?.get_partner()) {
            const partner = order.get_partner();
            const verification = await this.getVerificationData(partner.id);
            this.state.verificationData = verification;
        } else {
            this.state.verificationData = null;
        }
    }

    onVerificationUpdated(verification) {
        this.state.verificationData = verification;
    }

    async getVerificationData(partnerId) {
        try {
            return await this.rpc("/cafe/verification/get", { partner_id: partnerId });
        } catch (error) {
            console.error("Failed to get verification data:", error);
            return null;
        }
    }

    getStatusClass(status) {
        const classes = {
            verified: "text-success",
            pending: "text-warning",
            rejected: "text-danger",
            expired: "text-secondary",
        };
        return classes[status] || "";
    }

    getMembershipLabel(type) {
        const labels = {
            regular: "Regular",
            student: "Student",
            corporate: "Corporate",
        };
        return labels[type] || type;
    }

    getStatusLabel(status) {
        const labels = {
            verified: "Verified",
            pending: "Pending",
            rejected: "Rejected",
            expired: "Expired",
        };
        return labels[status] || status;
    }

    isEligible() {
        if (!this.state.verificationData) return false;
        return this.state.verificationData.is_membership_eligible;
    }

    getDiscount() {
        if (!this.state.verificationData) return 0;
        const type = this.state.verificationData.membership_type;
        if (type === "student") return "10%";
        if (type === "corporate") return "15%";
        return "0%";
    }
}

CustomerVerificationWidget.template = "cafe_promotion_verification.CustomerVerificationWidget";

registry.category("pos").add("customer_verification_widget", {
    Component: CustomerVerificationWidget,
    condition: (env) => env.services.pos.config?.iface_cashdrawer !== undefined,
});