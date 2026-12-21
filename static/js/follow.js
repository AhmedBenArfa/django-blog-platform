/*
 * « Suivre / Ne plus suivre » un auteur sans rechargement de la page.
 *
 * Même principe que likes.js : le bouton est un vrai formulaire POST (avec jeton
 * CSRF) qui fonctionne sans JavaScript. Ce script intercepte l'envoi, appelle la
 * vue toggle_follow avec fetch, puis met à jour le bouton et le nombre d'abonnés.
 */
(function () {
    "use strict";

    /** Met le bouton dans l'état « abonné » ou « non abonné ». */
    function updateButton(button, following) {
        button.classList.toggle("btn-primary", following);
        button.classList.toggle("btn-outline-primary", !following);
        button.setAttribute("aria-pressed", following ? "true" : "false");

        const icon = button.querySelector("i");
        icon.classList.toggle("bi-person-check-fill", following);
        icon.classList.toggle("bi-person-plus", !following);

        button.querySelector("[data-follow-label]").textContent = following ? "Abonné" : "Suivre";
    }

    /** Met à jour le compteur d'abonnés de la page (avec l'accord : 0 et 1 au singulier). */
    function updateFollowersCount(count) {
        const value = document.querySelector("[data-stat=followers]");
        const label = document.querySelector("[data-stat-label=followers]");
        if (value) {
            value.textContent = count;
        }
        if (label) {
            label.textContent = count > 1 ? "abonnés" : "abonné";
        }
    }

    async function handleSubmit(event) {
        event.preventDefault(); // on remplace l'envoi classique par fetch
        const form = event.currentTarget;
        const button = form.querySelector("button");
        const csrfToken = form.querySelector("input[name=csrfmiddlewaretoken]").value;

        button.disabled = true; // évite les doubles clics pendant la requête
        try {
            const response = await fetch(form.action, {
                method: "POST",
                headers: {
                    "X-CSRFToken": csrfToken,
                    "X-Requested-With": "XMLHttpRequest", // la vue répond alors en JSON
                    "Accept": "application/json",
                },
                credentials: "same-origin",
            });

            if (response.status === 401) {
                // Session expirée : la vue indique où se connecter.
                const data = await response.json();
                window.location.href = data.login_url;
                return;
            }
            if (!response.ok) {
                throw new Error("Réponse inattendue du serveur : " + response.status);
            }

            const data = await response.json();
            updateButton(button, data.following);
            updateFollowersCount(data.followers_count);
        } catch (error) {
            // En cas de problème, on bascule sur l'envoi classique du formulaire
            // (form.submit() ne redéclenche pas cet écouteur).
            console.error(error);
            form.submit();
        } finally {
            button.disabled = false;
        }
    }

    document.querySelectorAll("form[data-follow-form]").forEach(function (form) {
        form.addEventListener("submit", handleSubmit);
    });
})();
