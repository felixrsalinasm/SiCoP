// SiCoP: menú lateral en pantallas pequeñas y resaltado de la sección actual.
document.addEventListener('DOMContentLoaded', function () {
    var boton = document.querySelector('[data-menu-toggle]');
    if (boton) {
        boton.addEventListener('click', function () {
            var abierto = document.body.classList.toggle('menu-abierto');
            boton.setAttribute('aria-expanded', abierto ? 'true' : 'false');
        });
    }

    // Marca el enlace del menú cuya ruta coincide mejor con la página actual.
    var ruta = window.location.pathname;
    var mejor = null;
    document.querySelectorAll('.sidebar a').forEach(function (enlace) {
        var destino = new URL(enlace.href, window.location.origin).pathname;
        if (ruta.indexOf(destino) === 0 && (!mejor || destino.length > mejor.ruta.length)) {
            mejor = { enlace: enlace, ruta: destino };
        }
    });
    if (mejor) {
        mejor.enlace.classList.add('activo');
        mejor.enlace.setAttribute('aria-current', 'page');
    }
});
