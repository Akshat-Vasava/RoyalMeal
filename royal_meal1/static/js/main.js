
/* THE ROYAL_MEAL JAVASCRIPT */

// 1. Check JavaScript is connected
console.log("THE ROYAL_MEAL website loaded!");

// 2. Select all navigation links
const navLinks = document.querySelectorAll(".nav-links a");

console.log("Navigation links:", navLinks.length);

// 3. Select all buttons
const buttons = document.querySelectorAll("button");

console.log("Buttons found:", buttons.length);

// 4. Add click event to buttons
buttons.forEach(function(button) {

    button.addEventListener("click", function() {

        console.log("Button clicked:", button.innerText);

    });

});


// FOOD CATEGORY AND VEG FILTER

document.addEventListener("DOMContentLoaded", function () {

    const categoryButtons =
        document.querySelectorAll(".category-btn");

    const foodButtons =
        document.querySelectorAll(".food-filter");

    const foodCards =
        document.querySelectorAll(".food-card");

    const noFood = document.getElementById("noFood");

    let selectedCategory = "all";
    let selectedType = "all";

    function filterFood() {

        let visibleCount = 0;

        foodCards.forEach(function (card) {

            const category = card.dataset.category;
            const type = card.dataset.type;

            const categoryMatch =
                selectedCategory === "all" ||
                category === selectedCategory;

            const typeMatch =
                selectedType === "all" ||
                type === selectedType;

            if (categoryMatch && typeMatch) {

                card.classList.remove("hide");
                visibleCount++;

            } else {

                card.classList.add("hide");

            }

        });

        if (noFood) {
            noFood.style.display =
                visibleCount === 0 ? "block" : "none";
        }
    }

    // CATEGORY CLICK

    categoryButtons.forEach(function (button) {

        button.addEventListener("click", function () {

            categoryButtons.forEach(btn =>
                btn.classList.remove("active")
            );

            button.classList.add("active");

            selectedCategory = button.dataset.category;

            filterFood();

        });

    });

    // VEG / NON VEG CLICK

    foodButtons.forEach(function (button) {

        button.addEventListener("click", function () {

            foodButtons.forEach(btn =>
                btn.classList.remove("active")
            );

            button.classList.add("active");

            selectedType = button.dataset.type;

            filterFood();

        });

    });

});

document.addEventListener("DOMContentLoaded", function () {

    const form = document.getElementById("deliveryProfileForm");
    const message = document.getElementById("profileMessage");

    if (!form) return;

    form.addEventListener("submit", function (event) {

        event.preventDefault();

        const mobile = document.getElementById("mobile").value;
        const pincode = document.getElementById("pincode").value;

        if (!/^[0-9]{10}$/.test(mobile)) {
            message.style.color = "red";
            message.textContent = "Please enter a valid 10-digit mobile number.";
            return;
        }

        if (!/^[0-9]{6}$/.test(pincode)) {
            message.style.color = "red";
            message.textContent = "Please enter a valid 6-digit PIN Code.";
            return;
        }

        message.style.color = "green";
        message.textContent =
            "Form validated! Connect Django backend to save your profile.";

    });

});

document.addEventListener("DOMContentLoaded", function () {

    const form = document.querySelector(".register-card form");

    form.addEventListener("submit", function (event) {

        const password = document.querySelector(
            'input[name="password"]'
        ).value;

        const confirmPassword = document.querySelector(
            'input[name="confirm_password"]'
        ).value;

        if (password !== confirmPassword) {
            event.preventDefault();
            alert("Password and Confirm Password do not match!");
            return;
        }

    });

});

