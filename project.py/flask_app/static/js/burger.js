document.addEventListener('DOMContentLoaded', () => {
    const $navbarBurgers = Array.prototype.slice.call(document.querySelectorAll('.navbar-burger'), 0);
    
    if ($navbarBurgers.length > 0) {
        $navbarBurgers.forEach(el => {
            el.addEventListener('click', (e) => {
                e.stopPropagation(); // Предотвращаем всплытие, чтобы не закрыть сразу
                const target = el.dataset.target;
                const $target = document.getElementById(target);
                
                el.classList.toggle('is-active');
                $target.classList.toggle('is-active');
            });
        });

        // Закрытие меню при клике в любом месте документа
        document.addEventListener('click', (e) => {
            const $activeBurgers = document.querySelectorAll('.navbar-burger.is-active');
            
            $activeBurgers.forEach(el => {
                const target = el.dataset.target;
                const $target = document.getElementById(target);
                
                // Проверяем, был ли клик внутри меню или по бургеру
                if (!$target.contains(e.target) && e.target !== el) {
                    el.classList.remove('is-active');
                    $target.classList.remove('is-active');
                }
            });
        });

        // Предотвращаем закрытие при клике внутри меню
        document.querySelectorAll('.navbar-menu').forEach(menu => {
            menu.addEventListener('click', (e) => {
                e.stopPropagation();
            });
        });
    }
});