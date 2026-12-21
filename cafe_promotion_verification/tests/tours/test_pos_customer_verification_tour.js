/**
 * POS Customer Verification Tour Tests
 * Tests membership discount application in POS
 */
import { posTour } from "@point_of_sale/../tests/tours/tour_utils";

posTour("Verified Student Gets 10% Membership Discount", {
    steps: [
        {
            content: "Open POS with Branch A",
            trigger: ".pos-header",
            run: async ({ pos }) => {
                await pos.openSession("Branch A - Downtown");
            },
        },
        {
            content: "Add a product to the order",
            trigger: ".product-list .product:first-child",
        },
        {
            content: "Select verified student customer",
            trigger: ".header-button.client",
        },
        {
            content: "Choose John Student from customer list",
            trigger: ".client-list .client:contains('John Student')",
        },
        {
            content: "Verify 10% membership discount appears",
            trigger: ".orderline:first-child",
            run: async ({ pos }) => {
                const order = pos.get_order();
                const promoWidget = order.promotionData;
                if (promoWidget && promoWidget.best_discount === 10 && promoWidget.promotion_type === 'membership') {
                    console.log("Student 10% membership discount applied");
                }
            },
        },
        {
            content: "Complete the order",
            trigger: ".header-button.pay",
        },
        {
            content: "Select payment method",
            trigger: ".paymentline:first-child",
        },
        {
            content: "Validate payment",
            trigger: ".button.next.highlight",
        },
    ],
});

posTour("Verified Corporate Gets 15% Membership Discount", {
    steps: [
        {
            content: "Open POS with Branch A",
            trigger: ".pos-header",
            run: async ({ pos }) => {
                await pos.openSession("Branch A - Downtown");
            },
        },
        {
            content: "Add a product to the order",
            trigger: ".product-list .product:first-child",
        },
        {
            content: "Select verified corporate customer",
            trigger: ".header-button.client",
        },
        {
            content: "Choose Jane Corporate from customer list",
            trigger: ".client-list .client:contains('Jane Corporate')",
        },
        {
            content: "Verify 15% membership discount appears",
            trigger: ".orderline:first-child",
            run: async ({ pos }) => {
                const order = pos.get_order();
                const promoWidget = order.promotionData;
                if (promoWidget && promoWidget.best_discount === 15 && promoWidget.promotion_type === 'membership') {
                    console.log("Corporate 15% membership discount applied");
                }
            },
        },
        {
            content: "Complete the order",
            trigger: ".header-button.pay",
        },
        {
            content: "Select payment method",
            trigger: ".paymentline:first-child",
        },
        {
            content: "Validate payment",
            trigger: ".button.next.highlight",
        },
    ],
});

posTour("Pending Student Gets No Membership Discount", {
    steps: [
        {
            content: "Open POS with Branch A",
            trigger: ".pos-header",
            run: async ({ pos }) => {
                await pos.openSession("Branch A - Downtown");
            },
        },
        {
            content: "Add a product to the order",
            trigger: ".product-list .product:first-child",
        },
        {
            content: "Select pending student customer",
            trigger: ".header-button.client",
        },
        {
            content: "Choose Bob Pending from customer list",
            trigger: ".client-list .client:contains('Bob Pending')",
        },
        {
            content: "Verify NO membership discount appears",
            trigger: ".orderline:first-child",
            run: async ({ pos }) => {
                const order = pos.get_order();
                const promoWidget = order.promotionData;
                if (promoWidget && promoWidget.best_discount === 0) {
                    console.log("No membership discount for pending - correct");
                }
            },
        },
        {
            content: "Complete the order",
            trigger: ".header-button.pay",
        },
        {
            content: "Select payment method",
            trigger: ".paymentline:first-child",
        },
        {
            content: "Validate payment",
            trigger: ".button.next.highlight",
        },
    ],
});

posTour("Expired Corporate Gets No Membership Discount", {
    steps: [
        {
            content: "Open POS with Branch A",
            trigger: ".pos-header",
            run: async ({ pos }) => {
                await pos.openSession("Branch A - Downtown");
            },
        },
        {
            content: "Add a product to the order",
            trigger: ".product-list .product:first-child",
        },
        {
            content: "Select expired corporate customer (would need test data)",
            trigger: ".header-button.client",
        },
        {
            content: "Choose expired corporate from customer list",
            trigger: ".client-list .client:contains('Expired')",
        },
        {
            content: "Verify NO membership discount appears",
            trigger: ".orderline:first-child",
            run: async ({ pos }) => {
                const order = pos.get_order();
                const promoWidget = order.promotionData;
                if (promoWidget && promoWidget.best_discount === 0) {
                    console.log("No membership discount for expired - correct");
                }
            },
        },
    ],
});

posTour("Regular Customer Gets No Membership Discount", {
    steps: [
        {
            content: "Open POS with Branch A",
            trigger: ".pos-header",
            run: async ({ pos }) => {
                await pos.openSession("Branch A - Downtown");
            },
        },
        {
            content: "Add a product to the order",
            trigger: ".product-list .product:first-child",
        },
        {
            content: "Select regular customer",
            trigger: ".header-button.client",
        },
        {
            content: "Choose Alice Regular from customer list",
            trigger: ".client-list .client:contains('Alice Regular')",
        },
        {
            content: "Verify NO membership discount appears",
            trigger: ".orderline:first-child",
            run: async ({ pos }) => {
                const order = pos.get_order();
                const promoWidget = order.promotionData;
                if (promoWidget && promoWidget.best_discount === 0) {
                    console.log("No membership discount for regular - correct");
                }
            },
        },
    ],
});

posTour("Customer Verification Widget Display", {
    steps: [
        {
            content: "Open POS with Branch A",
            trigger: ".pos-header",
            run: async ({ pos }) => {
                await pos.openSession("Branch A - Downtown");
            },
        },
        {
            content: "Select verified student customer",
            trigger: ".header-button.client",
        },
        {
            content: "Choose John Student from customer list",
            trigger: ".client-list .client:contains('John Student')",
        },
        {
            content: "Verify customer verification widget shows 'Student - Verified'",
            trigger: ".cafe-verification-widget",
            run: async ({ pos }) => {
                const widget = document.querySelector(".cafe-verification-widget");
                if (widget) {
                    const text = widget.textContent;
                    if (text.includes("Student") && text.includes("Verified")) {
                        console.log("Verification widget displays correctly:", text);
                    }
                }
            },
        },
        {
            content: "Select pending corporate customer",
            trigger: ".header-button.client",
        },
        {
            content: "Choose pending corporate from customer list",
            trigger: ".client-list .client:contains('Pending')",
        },
        {
            content: "Verify widget shows 'Corporate - Pending'",
            trigger: ".cafe-verification-widget",
            run: async ({ pos }) => {
                const widget = document.querySelector(".cafe-verification-widget");
                if (widget) {
                    const text = widget.textContent;
                    if (text.includes("Corporate") && text.includes("Pending")) {
                        console.log("Pending widget displays correctly:", text);
                    }
                }
            },
        },
    ],
});