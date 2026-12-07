'use strict';
document.querySelectorAll('.auth-input input[type="password"]').forEach((input) => {
    const wrapper = input.parentElement;
    const button = document.createElement('button');
    wrapper.classList.add('has-toggle');
    button.type = 'button';
    button.className = 'auth-toggle';
    button.textContent = 'Mostrar';
    button.setAttribute('aria-label', 'Mostrar contraseña');
    button.setAttribute('aria-controls', input.id);
    button.addEventListener('click', () => {
        const visible = input.type === 'password';
        input.type = visible ? 'text' : 'password';
        button.textContent = visible ? 'Ocultar' : 'Mostrar';
        button.setAttribute('aria-label', visible ? 'Ocultar contraseña' : 'Mostrar contraseña');
    });
    wrapper.append(button);
});

document.querySelectorAll('input[name="document"][pattern="[0-9]+"]').forEach((input) => {
    const checkDigits = () => {
        const value = input.value;
        input.setCustomValidity(
            value && !/^\d+$/.test(value)
                ? 'El número de documento debe contener únicamente caracteres numéricos.'
                : ''
        );
    };
    input.addEventListener('input', checkDigits);
    checkDigits();
});
