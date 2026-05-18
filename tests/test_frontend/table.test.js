import { DataTable } from '../../src/frontend/js/components/table.js';

describe('DataTable Component', () => {
    let container;
    const sampleData = [
        { id: '1', name: 'Alice', age: 30, role: 'Admin' },
        { id: '2', name: 'Bob', age: 25, role: 'User' },
        { id: '3', name: 'Charlie', age: 35, role: 'Moderator' },
        { id: '4', name: 'Diana', age: 28, role: 'User' },
        { id: '5', name: 'Eve', age: 32, role: 'Admin' }
    ];
    const columns = [
        { key: 'name', label: 'Name', sortable: true },
        { key: 'age', label: 'Age', sortable: true },
        { key: 'role', label: 'Role' }
    ];

    beforeEach(() => {
        container = document.createElement('div');
        document.body.appendChild(container);
    });

    afterEach(() => {
        document.body.removeChild(container);
    });

    test('renders table with data', () => {
        const table = new DataTable({ columns, data: sampleData });
        table.mount(container);
        
        expect(container.querySelector('.data-table')).toBeTruthy();
        expect(container.querySelectorAll('thead th').length).toBe(columns.length);
        expect(container.querySelectorAll('tbody tr').length).toBe(5);
    });

    test('shows no data message', () => {
        const table = new DataTable({ columns, data: [] });
        table.mount(container);
        
        expect(container.querySelector('.no-data')).toBeTruthy();
        expect(container.querySelector('.no-data td').textContent).toContain('No data available');
    });

    test('sorting works', () => {
        const table = new DataTable({ columns, data: sampleData });
        table.mount(container);
        
        const nameHeader = container.querySelector('th[data-column="name"]');
        expect(nameHeader).toBeTruthy();
        
        // Initial sort direction
        nameHeader.click();
        expect(table.sortColumn).toBe('name');
        expect(table.sortDirection).toBe('asc');
        
        // Second click changes direction
        nameHeader.click();
        expect(table.sortDirection).toBe('desc');
    });

    test('pagination works', () => {
        const table = new DataTable({ columns, data: sampleData, pageSize: 2 });
        table.mount(container);
        
        // Should show 2 rows per page
        expect(container.querySelectorAll('tbody tr').length).toBe(2);
        expect(container.querySelector('.pagination-info').textContent).toContain('Page 1 of 3');
        
        // Click next
        const nextBtn = container.querySelector('.pagination-btn.next');
        expect(nextBtn).toBeTruthy();
        nextBtn.click();
        
        // After re-render, page should be 2
        expect(table.currentPage).toBe(2);
    });

    test('row selection works', () => {
        const table = new DataTable({ 
            columns, 
            data: sampleData, 
            selectable: true 
        });
        const mockSelectionChange = jest.fn();
        table.onSelectionChange = mockSelectionChange;
        table.mount(container);
        
        const checkboxes = container.querySelectorAll('.row-select');
        expect(checkboxes.length).toBe(5);
        
        // Select first row
        checkboxes[0].click();
        expect(table.selectedRows.has('1')).toBe(true);
        expect(mockSelectionChange).toHaveBeenCalledWith(['1']);
        
        // Select all
        const selectAll = container.querySelector('.select-all');
        selectAll.click();
        expect(table.selectedRows.size).toBe(5);
    });

    test('row click callback', () => {
        const mockRowClick = jest.fn();
        const table = new DataTable({ 
            columns, 
            data: sampleData,
            onRowClick: mockRowClick 
        });
        table.mount(container);
        
        const firstRow = container.querySelector('tbody tr');
        expect(firstRow).toBeTruthy();
        
        // Click row (not on checkbox)
        firstRow.click();
        expect(mockRowClick).toHaveBeenCalledWith(sampleData[0]);
    });

    test('custom column rendering', () => {
        const customColumns = [
            { 
                key: 'name', 
                label: 'Name',
                render: (value, row) => `<strong>${value}</strong> (${row.age})`
            }
        ];
        const table = new DataTable({ columns: customColumns, data: [sampleData[0]] });
        table.mount(container);
        
        const cell = container.querySelector('tbody td');
        expect(cell.innerHTML).toContain('<strong>');
        expect(cell.textContent).toContain('Alice');
        expect(cell.textContent).toContain('30');
    });
});