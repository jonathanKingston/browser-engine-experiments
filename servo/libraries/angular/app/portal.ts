import { Directive, ElementRef, inject, type OnDestroy, type OnInit } from '@angular/core';

// Angular's portals are in the separate CDK, so this moves the element itself.
@Directive({ selector: '[domPortal]' })
export class DomPortal implements OnInit, OnDestroy {
  private element = inject<ElementRef<HTMLElement>>(ElementRef).nativeElement;
  ngOnInit() {
    queueMicrotask(() => {
      document.getElementById('portal-root')!.append(this.element);
      this.element.querySelector<HTMLElement>('#modal-close')!.focus();
    });
  }
  ngOnDestroy() { this.element.remove(); }
}
