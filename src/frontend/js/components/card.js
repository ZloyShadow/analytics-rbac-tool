/**
 * Card component
 * Reusable card container with header, body, and footer.
 */
export class Card {
    constructor(options = {}) {
        this.title = options.title || '';
        this.subtitle = options.subtitle || '';
        this.actions = options.actions || [];
        this.footer = options.footer || '';
        this.className = options.className || '';
        this.id = options.id || '';
    }

    /**
     * Set card title
     * @param {string} title
     */
    setTitle(title) {
        this.title = title;
        return this;
    }

    /**
     * Add an action button
     * @param {Object} action - { label, onClick, icon, variant }
     */
    addAction(action) {
        this.actions.push(action);
        return this;
    }

    /**
     * Set footer content
     * @param {string|HTMLElement} footer
     */
    setFooter(footer) {
        this.footer = footer;
        return this;
    }

    /**
     * Render card HTML
     * @param {string} content - Inner HTML content
     * @returns {string} HTML string
     */
    render(content = '') {
        const headerHtml = this.renderHeader();
        const footerHtml = this.renderFooter();
        const classAttr = this.className ? ` class="${this.className}"` : '';
        const idAttr = this.id ? ` id="${this.id}"` : '';
        return `
            <div${idAttr}${classAttr}>
                ${headerHtml}
                <div class="card-body">
                    ${content}
                </div>
                ${footerHtml}
            </div>
        `;
    }

    /**
     * Render card header
     * @private
     */
    renderHeader() {
        if (!this.title && this.actions.length === 0) {
            return '';
        }
        const titleHtml = this.title ? `<h3 class="card-title">${this.title}</h3>` : '';
        const subtitleHtml = this.subtitle ? `<p class="card-subtitle">${this.subtitle}</p>` : '';
        const actionsHtml = this.renderActions();
        return `
            <div class="card-header">
                <div class="card-header-content">
                    ${titleHtml}
                    ${subtitleHtml}
                </div>
                ${actionsHtml}
            </div>
        `;
    }

    /**
     * Render action buttons
     * @private
     */
    renderActions() {
        if (this.actions.length === 0) {
            return '';
        }
        const buttons = this.actions.map(action => {
            const icon = action.icon ? `<span class="icon">${action.icon}</span>` : '';
            const variant = action.variant ? ` btn-${action.variant}` : '';
            return `
                <button class="btn${variant} ${action.className || ''}" 
                        data-action="${action.label}"
                        title="${action.title || action.label}">
                    ${icon}${action.label}
                </button>
            `;
        }).join('');
        return `<div class="card-actions">${buttons}</div>`;
    }

    /**
     * Render card footer
     * @private
     */
    renderFooter() {
        if (!this.footer) {
            return '';
        }
        const footerContent = typeof this.footer === 'string' 
            ? this.footer 
            : this.footer.outerHTML || this.footer;
        return `<div class="card-footer">${footerContent}</div>`;
    }

    /**
     * Mount card into a container
     * @param {HTMLElement|string} container - Container element or selector
     * @param {string} content - Inner HTML content
     * @returns {HTMLElement} The created card element
     */
    mount(container, content = '') {
        const containerEl = typeof container === 'string' 
            ? document.querySelector(container) 
            : container;
        if (!containerEl) {
            console.error('Card container not found');
            return null;
        }
        containerEl.innerHTML = this.render(content);
        const cardEl = containerEl.firstElementChild;
        this.attachEvents(cardEl);
        return cardEl;
    }

    /**
     * Attach event listeners to action buttons
     * @param {HTMLElement} cardElement
     */
    attachEvents(cardElement) {
        this.actions.forEach(action => {
            if (action.onClick) {
                const button = cardElement.querySelector(`[data-action="${action.label}"]`);
                if (button) {
                    button.addEventListener('click', action.onClick);
                }
            }
        });
    }
}