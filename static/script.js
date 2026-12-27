/* =========================================
   GROCERY SHOP MANAGEMENT SYSTEM
   MAIN JAVASCRIPT
   ========================================= */

document.addEventListener("DOMContentLoaded", function () {

    console.log("Grocery Shop Management System Loaded");

    /* =========================================
       AUTO HIDE FLASH MESSAGES
       ========================================= */

    const alerts = document.querySelectorAll(
        ".alert, .flash"
    );

    alerts.forEach(function (alert) {

        setTimeout(function () {

            alert.style.transition = "opacity 0.5s";
            alert.style.opacity = "0";

            setTimeout(function () {
                alert.remove();
            }, 500);

        }, 4000);

    });


    /* =========================================
       SEARCH PRODUCTS
       ========================================= */

    const searchInput = document.getElementById(
        "searchInput"
    );

    const productCards = document.querySelectorAll(
        ".product-card"
    );

    if (searchInput && productCards.length > 0) {

        searchInput.addEventListener(
            "input",
            function () {

                const searchText =
                    searchInput.value
                        .toLowerCase()
                        .trim();

                productCards.forEach(
                    function (card) {

                        const text =
                            card.innerText.toLowerCase();

                        if (text.includes(searchText)) {

                            card.style.display = "";

                        } else {

                            card.style.display = "none";

                        }

                    }
                );

            }
        );

    }


    /* =========================================
       QUANTITY VALIDATION
       ========================================= */

    const quantityInputs =
        document.querySelectorAll(
            'input[name="quantity"]'
        );

    quantityInputs.forEach(
        function (input) {

            input.addEventListener(
                "change",
                function () {

                    let value =
                        parseInt(input.value);

                    if (isNaN(value) || value < 1) {

                        input.value = 1;

                    }

                }
            );

        }
    );


    /* =========================================
       DELETE CONFIRMATION
       ========================================= */

    const deleteButtons =
        document.querySelectorAll(
            ".delete-btn"
        );

    deleteButtons.forEach(
        function (button) {

            button.addEventListener(
                "click",
                function (event) {

                    const confirmed =
                        confirm(
                            "Are you sure you want to delete this product?"
                        );

                    if (!confirmed) {

                        event.preventDefault();

                    }

                }
            );

        }
    );


    /* =========================================
       ADD TO CART BUTTON
       ========================================= */

    const addCartForms =
        document.querySelectorAll(
            ".add-cart-form"
        );

    addCartForms.forEach(
        function (form) {

            form.addEventListener(
                "submit",
                function (event) {

                    const quantity =
                        form.querySelector(
                            'input[name="quantity"]'
                        );

                    if (quantity) {

                        const value =
                            parseInt(quantity.value);

                        if (
                            isNaN(value) ||
                            value <= 0
                        ) {

                            event.preventDefault();

                            alert(
                                "Please enter a valid quantity."
                            );

                            quantity.focus();

                        }

                    }

                }
            );

        }
    );


    /* =========================================
       CHECKOUT CONFIRMATION
       ========================================= */

    const checkoutForm =
        document.getElementById(
            "checkoutForm"
        );

    if (checkoutForm) {

        checkoutForm.addEventListener(
            "submit",
            function (event) {

                const paymentMethod =
                    document.getElementById(
                        "payment_method"
                    );

                if (
                    paymentMethod &&
                    paymentMethod.value === ""
                ) {

                    event.preventDefault();

                    alert(
                        "Please select a payment method."
                    );

                    paymentMethod.focus();

                    return;

                }

                const confirmed =
                    confirm(
                        "Are you sure you want to place this order?"
                    );

                if (!confirmed) {

                    event.preventDefault();

                }

            }
        );

    }


    /* =========================================
       REGISTER PASSWORD VALIDATION
       ========================================= */

    const password =
        document.getElementById(
            "password"
        );

    const confirmPassword =
        document.getElementById(
            "confirm_password"
        );

    if (password && confirmPassword) {

        confirmPassword.addEventListener(
            "input",
            function () {

                if (
                    password.value !==
                    confirmPassword.value
                ) {

                    confirmPassword.style.borderColor =
                        "#dc3545";

                } else {

                    confirmPassword.style.borderColor =
                        "#198754";

                }

            }
        );

    }


    /* =========================================
       PREVENT NEGATIVE NUMBERS
       ========================================= */

    const numberInputs =
        document.querySelectorAll(
            'input[type="number"]'
        );

    numberInputs.forEach(
        function (input) {

            input.addEventListener(
                "input",
                function () {

                    if (
                        input.value !== "" &&
                        Number(input.value) < 0
                    ) {

                        input.value = 0;

                    }

                }
            );

        }
    );


    /* =========================================
       CURRENT YEAR
       ========================================= */

    const yearElements =
        document.querySelectorAll(
            ".current-year"
        );

    yearElements.forEach(
        function (element) {

            element.textContent =
                new Date().getFullYear();

        }
    );

});


/* =========================================
   SHOW / HIDE PASSWORD
   ========================================= */

function togglePassword(inputId) {

    const input =
        document.getElementById(inputId);

    if (!input) {
        return;
    }

    if (input.type === "password") {

        input.type = "text";

    } else {

        input.type = "password";

    }

}


/* =========================================
   FILTER PRODUCTS BY CATEGORY
   ========================================= */

function filterCategory(category) {

    const products =
        document.querySelectorAll(
            ".product-card"
        );

    products.forEach(
        function (product) {

            const productCategory =
                product.dataset.category;

            if (
                category === "all" ||
                productCategory === category
            ) {

                product.style.display = "";

            } else {

                product.style.display = "none";

            }

        }
    );

}


/* =========================================
   SCROLL TO TOP
   ========================================= */

function scrollToTop() {

    window.scrollTo({
        top: 0,
        behavior: "smooth"
    });

}