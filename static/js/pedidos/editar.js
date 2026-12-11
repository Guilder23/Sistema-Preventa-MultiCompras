(function () {
    'use strict';

    function parseJson(id) {
        const element = document.getElementById(id);
        if (!element) return null;
        try {
            return JSON.parse(element.textContent || 'null');
        } catch {
            return null;
        }
    }

    function parsePrecio(value) {
        const precio = parseFloat(String(value || '0').replace(',', '.'));
        return Number.isFinite(precio) ? precio : 0;
    }

    function setError(message) {
        const error = document.getElementById('pedidoEditarError');
        if (!error) return;
        error.textContent = message || '';
        error.classList.toggle('d-none', !message);
    }

    function normalizeText(value) {
        return String(value || '').trim().toLowerCase();
    }

    function attachAutocomplete(input, hiddenId, products, onPick) {
        const dropdown = document.createElement('div');
        dropdown.className = 'ac-dropdown ac-dropdown-floating d-none';
        document.body.appendChild(dropdown);
        let filtered = [];
        let activeIndex = -1;

        function place() {
            const rect = input.getBoundingClientRect();
            const width = Math.min(rect.width, window.innerWidth - 16);
            const left = Math.min(Math.max(rect.left, 8), window.innerWidth - width - 8);
            dropdown.style.left = `${left}px`;
            dropdown.style.top = `${rect.bottom + 4}px`;
            dropdown.style.width = `${width}px`;
        }

        function hide() {
            dropdown.classList.add('d-none');
            dropdown.innerHTML = '';
            activeIndex = -1;
        }

        function select(product) {
            input.value = product.label;
            hiddenId.value = String(product.id);
            input.classList.remove('is-invalid');
            hide();
            if (onPick) onPick();
        }

        function render() {
            dropdown.innerHTML = '';
            filtered.slice(0, 12).forEach((product, index) => {
                const option = document.createElement('button');
                option.type = 'button';
                option.className = `ac-item${index === activeIndex ? ' active' : ''}`;
                option.textContent = product.label;
                option.addEventListener('mousedown', (event) => {
                    event.preventDefault();
                    select(product);
                });
                dropdown.appendChild(option);
            });
            if (!filtered.length) {
                const empty = document.createElement('div');
                empty.className = 'ac-empty';
                empty.textContent = 'Sin resultados';
                dropdown.appendChild(empty);
            }
            place();
        }

        function filter() {
            const term = normalizeText(input.value);
            filtered = products.filter((product) => normalizeText(product.label).includes(term));
            activeIndex = filtered.length ? 0 : -1;
            render();
            dropdown.classList.remove('d-none');
        }

        input.addEventListener('focus', filter);
        input.addEventListener('input', () => {
            hiddenId.value = '';
            input.classList.remove('is-invalid');
            filter();
            if (onPick) onPick();
        });
        input.addEventListener('keydown', (event) => {
            if (dropdown.classList.contains('d-none')) return;
            if (event.key === 'ArrowDown' && filtered.length) {
                event.preventDefault();
                activeIndex = Math.min(activeIndex + 1, Math.min(filtered.length, 12) - 1);
                render();
            } else if (event.key === 'ArrowUp' && filtered.length) {
                event.preventDefault();
                activeIndex = Math.max(activeIndex - 1, 0);
                render();
            } else if (event.key === 'Enter' && filtered[activeIndex]) {
                event.preventDefault();
                select(filtered[activeIndex]);
            } else if (event.key === 'Escape') {
                hide();
            }
        });
        input.addEventListener('blur', () => {
            window.setTimeout(() => {
                const match = products.find((product) => product.label === input.value.trim());
                if (match) {
                    hiddenId.value = String(match.id);
                    input.classList.remove('is-invalid');
                    if (onPick) onPick();
                } else if (input.value.trim()) {
                    hiddenId.value = '';
                    input.classList.add('is-invalid');
                }
                hide();
            }, 120);
        });

        return {
            selectById(id) {
                const product = products.find((item) => String(item.id) === String(id));
                if (product) select(product);
            },
        };
    }

    document.addEventListener('DOMContentLoaded', function () {
        const products = parseJson('productos-data-pedidos') || [];
        const order = parseJson('pedido-editar-data') || {};
        const productsById = new Map(products.map((product) => [String(product.id), product]));
        const body = document.getElementById('itemsPedidoEditarBody');
        const form = document.getElementById('formEditarPedido');
        const dateInput = document.getElementById('editarPedidoFechaEntrega');
        const productList = document.getElementById('dlProductosPedidos');
        products.forEach((product) => {
            const option = document.createElement('option');
            option.value = product.label;
            productList.appendChild(option);
        });

        function getProduct(id) {
            return productsById.get(String(id)) || null;
        }

        function updateCartState() {
            const rows = Array.from(body.querySelectorAll('tr'));
            const selectedCount = rows.filter((row) => row.querySelector('.item-producto-id').value).length;
            document.getElementById('pedidoEditarCantidadItems').textContent = String(selectedCount);
            document.getElementById('pedidoEditarCarritoVacio').classList.toggle('d-none', rows.length > 0);
            document.getElementById('tablaItemsPedidoEditar').classList.toggle('d-none', rows.length === 0);
        }

        function calculateRow(row) {
            const product = getProduct(row.querySelector('.item-producto-id').value);
            const quantityInput = row.querySelector('.item-cantidad');
            const quantity = parseInt(quantityInput.value || '0', 10) || 0;
            const stock = parseInt(product?.stock || '0', 10) || 0;
            const basePrice = parsePrecio(product?.precio);
            const adjustCheckbox = row.querySelector('.item-aplicar-ajuste');
            const manualPrice = row.querySelector('.item-precio-manual');
            const applyAdjustment = Boolean(adjustCheckbox?.checked);
            const price = applyAdjustment ? parsePrecio(manualPrice?.value) : basePrice;

            row.querySelector('.item-stock').value = String(stock);
            row.querySelector('.item-precio').value = basePrice.toFixed(2);
            row.querySelector('.item-subtotal').value = (price * quantity).toFixed(2);
            quantityInput.max = stock > 0 ? String(stock) : '';
            quantityInput.classList.toggle('is-invalid', Boolean(product && quantity > stock));
            row.querySelector('.item-producto-buscar').classList.toggle(
                'is-invalid',
                Boolean(product && (stock === 0 || basePrice <= 0))
            );
            const adjustmentValue = row.querySelector('.item-aplicar-ajuste-valor');
            if (adjustmentValue) adjustmentValue.value = applyAdjustment ? '1' : '0';
            if (manualPrice) {
                manualPrice.disabled = !applyAdjustment;
                if (!applyAdjustment) manualPrice.value = '';
            }
        }

        function calculateTotal() {
            const total = Array.from(body.querySelectorAll('.item-subtotal'))
                .reduce((sum, input) => sum + parsePrecio(input.value), 0);
            document.getElementById('pedidoEditarTotal').textContent = total.toFixed(2);
            updateCartState();
        }

        function wireRow(row) {
            const productInput = row.querySelector('.item-producto-buscar');
            const productId = row.querySelector('.item-producto-id');
            attachAutocomplete(productInput, productId, products, () => {
                setError('');
                calculateRow(row);
                calculateTotal();
            });
            row.querySelector('.item-cantidad').addEventListener('input', () => {
                setError('');
                calculateRow(row);
                calculateTotal();
            });
            row.querySelector('.item-aplicar-ajuste')?.addEventListener('change', () => {
                calculateRow(row);
                calculateTotal();
            });
            row.querySelector('.item-precio-manual')?.addEventListener('input', () => {
                calculateRow(row);
                calculateTotal();
            });
            row.querySelector('.btn-quitar-item').addEventListener('click', () => {
                row.remove();
                calculateTotal();
            });
        }

        function addRow(item) {
            const template = document.getElementById('tplItemPedidoEditar');
            const row = template.content.firstElementChild.cloneNode(true);
            body.appendChild(row);
            wireRow(row);

            const product = item?.producto_id ? getProduct(item.producto_id) : null;
            if (product) {
                row.querySelector('.item-producto-id').value = String(product.id);
                row.querySelector('.item-producto-buscar').value = product.label;
            }
            if (item?.cantidad) row.querySelector('.item-cantidad').value = String(item.cantidad);
            const adjustment = row.querySelector('.item-aplicar-ajuste');
            if (adjustment) adjustment.checked = Boolean(item?.precio_ajustado);
            const manualPrice = row.querySelector('.item-precio-manual');
            if (manualPrice && item?.precio_ajustado) manualPrice.value = item.precio_manual || '';
            calculateRow(row);
            calculateTotal();
            return row;
        }

        function renderCatalog() {
            const grid = document.getElementById('editarPedidoProductosCatalogo');
            const search = normalizeText(document.getElementById('editarPedidoBuscarProducto').value);
            const matchingProducts = products.filter((product) => normalizeText(product.label).includes(search));
            grid.innerHTML = '';
            matchingProducts.forEach((product) => {
                const stock = parseInt(product.stock || '0', 10) || 0;
                const price = parsePrecio(product.precio);
                const available = stock > 0 && price > 0;
                const card = document.createElement('button');
                card.type = 'button';
                card.className = 'pedido-producto-card';
                card.disabled = !available;
                card.setAttribute(
                    'aria-label',
                    `${product.label}, Bs ${price.toFixed(2)}, stock ${stock}${available ? ', añadir al pedido' : ', no disponible'}`
                );

                const imageWrap = document.createElement('span');
                imageWrap.className = 'pedido-producto-imagen';
                const icon = document.createElement('i');
                icon.className = 'fas fa-box-open';
                imageWrap.appendChild(icon);
                if (product.foto) {
                    const image = document.createElement('img');
                    image.src = product.foto;
                    image.alt = '';
                    image.loading = 'lazy';
                    image.addEventListener('error', () => image.remove(), { once: true });
                    imageWrap.appendChild(image);
                }
                const name = document.createElement('span');
                name.className = 'pedido-producto-nombre';
                name.textContent = product.label;
                const priceBadge = document.createElement('span');
                priceBadge.className = 'pedido-producto-precio';
                priceBadge.textContent = `Bs ${price.toFixed(2)}`;
                const stockBadge = document.createElement('span');
                stockBadge.className = `pedido-producto-stock${available ? '' : ' agotado'}`;
                stockBadge.textContent = available ? `Stock: ${stock}` : 'No disponible';
                const addIcon = document.createElement('span');
                addIcon.className = 'pedido-producto-agregar';
                addIcon.innerHTML = '<i class="fas fa-cart-plus" aria-hidden="true"></i>';
                card.append(imageWrap, name, priceBadge, stockBadge, addIcon);
                card.addEventListener('click', () => addProduct(product.id));
                grid.appendChild(card);
            });
            document.getElementById('editarPedidoCatalogoSinResultados')
                .classList.toggle('d-none', matchingProducts.length > 0);
        }

        function addProduct(id) {
            const product = getProduct(id);
            if (!product) return;
            const existingRow = Array.from(body.querySelectorAll('tr')).find(
                (row) => row.querySelector('.item-producto-id').value === String(id)
            );
            if (existingRow) {
                const quantityInput = existingRow.querySelector('.item-cantidad');
                const quantity = parseInt(quantityInput.value || '1', 10) || 1;
                const stock = parseInt(product.stock || '0', 10) || 0;
                if (quantity >= stock) {
                    setError(`No hay más stock disponible de "${product.label}".`);
                    return;
                }
                quantityInput.value = String(quantity + 1);
                quantityInput.dispatchEvent(new Event('input', { bubbles: true }));
                return;
            }
            setError('');
            addRow({ producto_id: id, cantidad: 1 });
        }

        function todayIsoDate() {
            const now = new Date();
            return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}-${String(now.getDate()).padStart(2, '0')}`;
        }

        dateInput.min = todayIsoDate();
        document.getElementById('editarPedidoObs').value = order.observacion || '';
        dateInput.value = order.fecha_entrega_estimada || '';
        order.detalles?.forEach((item) => addRow(item));
        updateCartState();

        document.getElementById('btnAgregarItemEditar').addEventListener('click', () => addRow());
        document.getElementById('editarPedidoBuscarProducto').addEventListener('input', renderCatalog);
        renderCatalog();

        form.addEventListener('submit', (event) => {
            const errors = [];
            let valid = true;
            if (!dateInput.value) {
                valid = false;
                errors.push('Ingresa una fecha de entrega estimada.');
            } else if (dateInput.value < todayIsoDate()) {
                valid = false;
                errors.push('La fecha de entrega no puede ser menor a hoy.');
            }

            const rows = Array.from(body.querySelectorAll('tr'));
            if (!rows.length) {
                valid = false;
                errors.push('Agrega al menos un producto al pedido.');
            }
            rows.forEach((row, index) => {
                const searchInput = row.querySelector('.item-producto-buscar');
                const productIdInput = row.querySelector('.item-producto-id');
                const quantityInput = row.querySelector('.item-cantidad');
                const product = products.find((item) => item.label === searchInput.value.trim());
                if (!product) {
                    valid = false;
                    searchInput.classList.add('is-invalid');
                    errors.push(`Fila ${index + 1}: selecciona un producto válido.`);
                    return;
                }
                productIdInput.value = String(product.id);
                const stock = parseInt(product.stock || '0', 10) || 0;
                const quantity = parseInt(quantityInput.value || '0', 10) || 0;
                if (quantity > stock || quantity <= 0) {
                    valid = false;
                    quantityInput.classList.add('is-invalid');
                    errors.push(`Fila ${index + 1} (${product.label}): cantidad fuera del stock disponible.`);
                }
                if (stock <= 0 || parsePrecio(product.precio) <= 0) {
                    valid = false;
                    searchInput.classList.add('is-invalid');
                    errors.push(`Fila ${index + 1} (${product.label}): producto sin stock o precio válido.`);
                }
                const adjustment = row.querySelector('.item-aplicar-ajuste');
                const manualPrice = row.querySelector('.item-precio-manual');
                if (adjustment?.checked && parsePrecio(manualPrice?.value) <= 0) {
                    valid = false;
                    manualPrice.classList.add('is-invalid');
                    errors.push(`Fila ${index + 1} (${product.label}): ingresa un precio final válido.`);
                }
            });

            if (!valid) {
                event.preventDefault();
                setError(errors.join(' '));
            }
        });
    });
})();
