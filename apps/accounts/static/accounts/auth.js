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

const documentType = document.querySelector('select[name="document_type"]');
const documentNumber = document.querySelector('input[name="document"]');
if (documentType && documentNumber) {
    const updateDocumentRule = () => {
        const numeric = documentType.value !== 'PASSPORT';
        if (numeric) {
            documentNumber.setAttribute('inputmode', 'numeric');
            documentNumber.setAttribute('pattern', '[0-9]+');
            documentNumber.setAttribute('title', 'Ingresa únicamente caracteres numéricos.');
        } else {
            documentNumber.removeAttribute('inputmode');
            documentNumber.removeAttribute('pattern');
            documentNumber.removeAttribute('title');
        }
        const invalid = numeric && documentNumber.value && !/^[0-9]+$/.test(documentNumber.value);
        documentNumber.setCustomValidity(
            invalid ? 'El número de documento debe contener únicamente caracteres numéricos.' : ''
        );
    };
    documentType.addEventListener('change', updateDocumentRule);
    documentNumber.addEventListener('input', updateDocumentRule);
    updateDocumentRule();
}
