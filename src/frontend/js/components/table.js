/**
 * DataTable component
 * Renders a sortable, paginated data table.
 */
export class DataTable {
    constructor(options = {}) {
        this.columns = options.columns || [];
        this.data = options.data || [];
        this.pageSize = options.pageSize || 10;
        this.currentPage = 1;
        this.sortColumn = options.sortColumn || '';
        this.sortDirection = options.sortDirection || 'asc';
        this.selectable = options.selectable || false;
        this.selectedRows = new Set();
        this.onRowClick = options.onRowClick;
        this.onSelectionChange = options.onSelectionChange;
        this.className = options.className || '';
        this.id = options.id || '';
    }

    /**
     * Set table data
     * @param {Array} data
     */
    setData(data) {
        this.data = data;
        this.selectedRows.clear();
        this.currentPage = 1;
        return this;
    }

    /**
     * Add a column
     * @param {Object} column - { key, label, sortable, render }
     */
    addColumn(column) {
        this.columns.push(column);
        return this;
    }

    /**
     * Get total pages
     * @returns {number}
     */
    getTotalPages() {
        return Math.ceil(this.data.length / this.pageSize);
    }

    /**
     * Get current page data
     * @returns {Array}
     */
    getPageData() {
        const start = (this.currentPage - 1) * this.pageSize;
        const end = start + this.pageSize;
        let pageData = this.data.slice(start, end);
        
        // Apply sorting
        if (this.sortColumn) {
            pageData = [...pageData].sort((a, b) => {
                const aVal = a[this.sortColumn];
                const bVal = b[this.sortColumn];
                if (aVal < bVal) return this.sortDirection === 'asc' ? -1 : 1;
                if (aVal > bVal) return this.sortDirection === 'asc' ? 1 : -1;
                return 0;
            });
        }
        return pageData;
    }

    /**
     * Sort by column
     * @param {string} columnKey
     */
    sortBy(columnKey) {
        if (this.sortColumn === columnKey) {
            this.sortDirection = this.sortDirection === 'asc' ? 'desc' : 'asc';
        } else {
            this.sortColumn = columnKey;
            this.sortDirection = 'asc';
        }
        return this;
    }

    /**
     * Select/deselect all rows on current page
     * @param {boolean} selected
     */
    toggleSelectAll(selected) {
        const pageData = this.getPageData();
        if (selected) {
            pageData.forEach(row => this.selectedRows.add(row.id));
        } else {
            pageData.forEach(row => this.selectedRows.delete(row.id));
        }
        this.onSelectionChange && this.onSelectionChange(Array.from(this.selectedRows));
        return this;
    }

    /**
     * Toggle row selection
     * @param {string} rowId
     */
    toggleRowSelection(rowId) {
        if (this.selectedRows.has(rowId)) {
            this.selectedRows.delete(rowId);
        } else {
            this.selectedRows.add(rowId);
        }
        this.onSelectionChange && this.onSelectionChange(Array.from(this.selectedRows));
        return this;
    }

    /**
     * Render table HTML
     * @returns {string}
     */
    render() {
        const pageData = this.getPageData();
        const totalPages = this.getTotalPages();
        const classAttr = this.className ? ` class="${this.className}"` : '';
        const idAttr = this.id ? ` id="${this.id}"` : '';
        return `
            <div${idAttr}${classAttr}>
                <div class="table-container">
                    <table class="data-table">
                        <thead>${this.renderHeader()}</thead>
                        <tbody>${this.renderBody(pageData)}</tbody>
                    </table>
                    ${this.renderFooter(totalPages)}
                </div>
            </div>
        `;
    }

    /**
     * Render table header
     * @private
     */
    renderHeader() {
        const selectAllHtml = this.selectable ? `
            <th width="40">
                <input type="checkbox" class="select-all" 
                       ${this.isAllSelected() ? 'checked' : ''}>
            </th>
        ` : '';
        const columnsHtml = this.columns.map(col => {
            const sortableClass = col.sortable ? ' sortable' : '';
            const sortIcon = this.sortColumn === col.key 
                ? (this.sortDirection === 'asc' ? ' ↑' : ' ↓')
                : '';
            return `
                <th data-column="${col.key}" class="${sortableClass}">
                    ${col.label}${sortIcon}
                </th>
            `;
        }).join('');
        return `<tr>${selectAllHtml}${columnsHtml}</tr>`;
    }

    /**
     * Render table body
     * @param {Array} pageData
     * @private
     */
    renderBody(pageData) {
        if (pageData.length === 0) {
            return `
                <tr class="no-data">
                    <td colspan="${this.columns.length + (this.selectable ? 1 : 0)}">
                        No data available
                    </td>
                </tr>
            `;
        }
        return pageData.map(row => this.renderRow(row)).join('');
    }

    /**
     * Render a single row
     * @param {Object} row
     * @private
     */
    renderRow(row) {
        const selectCell = this.selectable ? `
            <td>
                <input type="checkbox" class="row-select" 
                       data-id="${row.id}"
                       ${this.selectedRows.has(row.id) ? 'checked' : ''}>
            </td>
        ` : '';
        const cells = this.columns.map(col => {
            const cellContent = col.render 
                ? col.render(row[col.key], row)
                : row[col.key] || '';
            return `<td>${cellContent}</td>`;
        }).join('');
        const rowClass = this.onRowClick ? ' clickable' : '';
        return `
            <tr data-id="${row.id}" class="${rowClass}">
                ${selectCell}${cells}
            </tr>
        `;
    }

    /**
     * Render table footer with pagination
     * @param {number} totalPages
     * @private
     */
    renderFooter(totalPages) {
        if (totalPages <= 1 && this.data.length <= this.pageSize) {
            return '';
        }
        const pageInfo = `Page ${this.currentPage} of ${totalPages}`;
        const prevDisabled = this.currentPage <= 1 ? ' disabled' : '';
        const nextDisabled = this.currentPage >= totalPages ? ' disabled' : '';
        return `
            <div class="table-footer">
                <div class="pagination">
                    <button class="pagination-btn prev"${prevDisabled}>Previous</button>
                    <span class="pagination-info">${pageInfo}</span>
                    <button class="pagination-btn next"${nextDisabled}>Next</button>
                </div>
            </div>
        `;
    }

    /**
     * Check if all rows on current page are selected
     * @private
     */
    isAllSelected() {
        const pageData = this.getPageData();
        if (pageData.length === 0) return false;
        return pageData.every(row => this.selectedRows.has(row.id));
    }

    /**
     * Mount table into a container
     * @param {HTMLElement|string} container
     * @returns {HTMLElement}
     */
    mount(container) {
        const containerEl = typeof container === 'string' 
            ? document.querySelector(container) 
            : container;
        if (!containerEl) {
            console.error('Table container not found');
            return null;
        }
        containerEl.innerHTML = this.render();
        const tableEl = containerEl.firstElementChild;
        this.attachEvents(tableEl);
        return tableEl;
    }

    /**
     * Attach event listeners
     * @param {HTMLElement} tableElement
     */
    attachEvents(tableElement) {
        // Sortable column headers
        tableElement.querySelectorAll('th.sortable').forEach(th => {
            th.addEventListener('click', () => {
                const column = th.dataset.column;
                this.sortBy(column);
                this.mount(tableElement.parentNode);
            });
        });

        // Select all checkbox
        const selectAll = tableElement.querySelector('.select-all');
        if (selectAll) {
            selectAll.addEventListener('change', (e) => {
                this.toggleSelectAll(e.target.checked);
                this.mount(tableElement.parentNode);
            });
        }

        // Row selection checkboxes
        tableElement.querySelectorAll('.row-select').forEach(cb => {
            cb.addEventListener('change', (e) => {
                const rowId = e.target.dataset.id;
                this.toggleRowSelection(rowId);
            });
        });

        // Row click
        if (this.onRowClick) {
            tableElement.querySelectorAll('tr.clickable').forEach(tr => {
                tr.addEventListener('click', (e) => {
                    if (!e.target.matches('input[type="checkbox"]')) {
                        const rowId = tr.dataset.id;
                        const row = this.data.find(r => r.id === rowId);
                        this.onRowClick(row);
                    }
                });
            });
        }

        // Pagination buttons
        const prevBtn = tableElement.querySelector('.pagination-btn.prev');
        const nextBtn = tableElement.querySelector('.pagination-btn.next');
        if (prevBtn) {
            prevBtn.addEventListener('click', () => {
                if (this.currentPage > 1) {
                    this.currentPage--;
                    this.mount(tableElement.parentNode);
                }
            });
        }
        if (nextBtn) {
            nextBtn.addEventListener('click', () => {
                if (this.currentPage < this.getTotalPages()) {
                    this.currentPage++;
                    this.mount(tableElement.parentNode);
                }
            });
        }
    }
}