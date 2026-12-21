/*
 * « J'aime » sans rechargement de la page.
 *
 * Le bouton est un vrai formulaire POST (avec jeton CSRF) : sans JavaScript,
 * il fonctionne en rechargeant la page. Ce script intercepte l'envoi, appelle
 * la vue toggle_like avec fetch, puis met à jour le bouton et le compteur.
 */
(function () {
    "use strict";

    /** Met le bouton dans l'état « aimé » ou « pas aimé » et affiche le nouveau total. */
    function updateButton(button, liked, likesCount) {
        button.classList.toggle("btn-danger", liked);
        button.classList.toggle("btn-outline-danger", !liked);
        button.setAttribute("aria-pressed", liked ? "true" : "false");
        button.title = liked ? "Je n'aime plus" : "J'aime";

        const icon = button.querySelector("i");
        icon.classList.toggle("bi-heart-fill", liked);
        icon.classList.toggle("bi-heart", !liked);

        button.querySelector("[data-like-count]").textContent = likesCount;
    }

    async function handleSubmit(event) {
        event.preventDefault(); // on remplace l'envoi classique par fetch
        const form = event.currentTarget;
        const button = form.querySelector("button");

        // Le jeton CSRF est déjà dans le formulaire ({% csrf_token %}) :
        // Django l'accepte aussi dans l'en-tête X-CSRFToken.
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
                credentials: "same-origin", // envoie le cookie de session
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
            updateButton(button, data.liked, data.likes_count);
        } catch (error) {
            // En cas de problème, on bascule sur l'envoi classique du formulaire
            // (form.submit() ne redéclenche pas cet écouteur).
            console.error(error);
            form.submit();
        } finally {
            button.disabled = false;
        }
    }

    document.querySelectorAll("form[data-like-form]").forEach(function (form) {
        form.addEventListener("submit", handleSubmit);
    });
})();
