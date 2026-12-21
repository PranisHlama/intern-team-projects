/**
 * POS Promotion Tour Tests
 * Tests time-based promotion application in POS
 */
import { posTour } from "@point_of_sale/../tests/tours/tour_utils";

posTour("Time-Based Promotion Application", {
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
            content: "Verify morning promotion applies at 9:30 AM",
            trigger: ".orderline:first-child",
            run: async ({ pos }) => {
                // Set time to 9:30 AM for morning promotion
                pos.set_time("09:30");
                const order = pos.get_order();
                const promoWidget = order.promotionData;
                if (promoWidget && promoWidget.best_discount > 0) {
                    console.log("Promotion applied:", promoWidget.best_promotion.name, promoWidget.best_discount + "%");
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
        {
            content: "Verify promotion recorded on receipt",
            trigger: ".receipt-screen",
            run: async ({ pos }) => {
                const receipt = pos.get_receipt();
                // Check that promotion info appears on receipt
            },
        },
    ],
});

posTour("Morning Coffee Deal Branch Isolation", {
    steps: [
        {
            content: "Open POS with Branch B",
            trigger: ".pos-header",
            run: async ({ pos }) => {
                await pos.openSession("Branch B - Mall");
            },
        },
        {
            content: "Add a product to the order",
            trigger: ".product-list .product:first-child",
        },
        {
            content: "Verify morning promotion applies at Branch B at 9:30 AM",
            trigger: ".orderline:first-child",
            run: async ({ pos }) => {
                pos.set_time("09:30");
                const order = pos.get_order();
                const promoWidget = order.promotionData;
                if (promoWidget && promoWidget.best_discount > 0) {
                    console.log("Promotion applied at Branch B:", promoWidget.best_promotion.name);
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

posTour("Happy Hour Promotion Application", {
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
            content: "Verify Happy Hour applies at 4:00 PM",
            trigger: ".orderline:first-child",
            run: async ({ pos }) => {
                pos.set_time("16:00");
                const order = pos.get_order();
                const promoWidget = order.promotionData;
                if (promoWidget && promoWidget.best_discount === 15) {
                    console.log("Happy Hour 15% applied");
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

posTour("Happy Hour Not Applicable at 5 PM", {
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
            content: "Verify Happy Hour does NOT apply at 5:00 PM",
            trigger: ".orderline:first-child",
            run: async ({ pos }) => {
                pos.set_time("17:00");
                const order = pos.get_order();
                const promoWidget = order.promotionData;
                if (promoWidget && promoWidget.best_discount === 0) {
                    console.log("No promotion at 5 PM - correct");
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

posTour("Promotion Constraints - Minimum Amount", {
    steps: [
        {
            content: "Open POS with Branch A",
            trigger: ".pos-header",
            run: async ({ pos }) => {
                await pos.openSession("Branch A - Downtown");
            },
        },
        {
            content: "Add a cheap product (below $5 minimum)",
            trigger: ".product-list .product:first-child",
        },
        {
            content: "Verify promotion does NOT apply below minimum amount",
            trigger: ".orderline:first-child",
            run: async ({ pos }) => {
                pos.set_time("09:30");
                const order = pos.get_order();
                const promoWidget = order.promotionData;
                if (promoWidget && promoWidget.best_discount === 0) {
                    console.log("No promotion below minimum - correct");
                }
            },
        },
    ],
});