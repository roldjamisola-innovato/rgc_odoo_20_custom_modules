/** @odoo-module **/

import { registry } from "@web/core/registry";
import { CharField, charField } from "@web/views/fields/char/char_field";

export class SeqDiscountLiveField extends CharField {
    onInput(ev) {
        super.onInput(ev);
        this.props.update(ev.target.value);
    }
}

export const seqDiscountLiveField = {
    ...charField,
    component: SeqDiscountLiveField,
};

registry.category("fields").add("seq_discount_live", seqDiscountLiveField);
