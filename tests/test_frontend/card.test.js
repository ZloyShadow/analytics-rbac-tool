import { Card } from '../../src/frontend/js/components/card.js';

describe('Card Component', () => {
    let container;

    beforeEach(() => {
        container = document.createElement('div');
        document.body.appendChild(container);
    });

    afterEach(() => {
        document.body.removeChild(container);
    });

    test('renders basic card with title', () => {
        const card = new Card({ title: 'Test Card' });
        card.mount(container, '<p>Card content</p>');
        
        expect(container.querySelector('.card-title')).toBeTruthy();
        expect(container.querySelector('.card-title').textContent).toBe('Test Card');
        expect(container.querySelector('.card-body')).toBeTruthy();
        expect(container.querySelector('.card-body').innerHTML).toContain('Card content');
    });

    test('renders card with subtitle', () => {
        const card = new Card({ title: 'Test', subtitle: 'Subtitle text' });
        card.mount(container);
        
        expect(container.querySelector('.card-subtitle')).toBeTruthy();
        expect(container.querySelector('.card-subtitle').textContent).toBe('Subtitle text');
    });

    test('renders card with actions', () => {
        const mockClick = jest.fn();
        const card = new Card({
            title: 'Test',
            actions: [
                { label: 'Edit', onClick: mockClick },
                { label: 'Delete', variant: 'danger' }
            ]
        });
        card.mount(container);
        
        const buttons = container.querySelectorAll('.card-actions button');
        expect(buttons.length).toBe(2);
        expect(buttons[0].textContent).toContain('Edit');
        expect(buttons[1].textContent).toContain('Delete');
        expect(buttons[1].classList.contains('btn-danger')).toBe(true);
        
        // Test action click
        buttons[0].click();
        expect(mockClick).toHaveBeenCalledTimes(1);
    });

    test('renders card with footer', () => {
        const card = new Card({ footer: 'Footer content' });
        card.mount(container);
        
        expect(container.querySelector('.card-footer')).toBeTruthy();
        expect(container.querySelector('.card-footer').textContent).toBe('Footer content');
    });

    test('chaining methods works', () => {
        const card = new Card()
            .setTitle('Chained Title')
            .addAction({ label: 'Action 1' })
            .setFooter('Chained Footer');
        
        card.mount(container);
        
        expect(container.querySelector('.card-title').textContent).toBe('Chained Title');
        expect(container.querySelector('.card-actions button').textContent).toContain('Action 1');
        expect(container.querySelector('.card-footer').textContent).toBe('Chained Footer');
    });

    test('card without header when no title and actions', () => {
        const card = new Card();
        card.mount(container);
        
        expect(container.querySelector('.card-header')).toBeFalsy();
        expect(container.querySelector('.card-body')).toBeTruthy();
    });
});