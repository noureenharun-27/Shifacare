import {describe,it,expect} from 'vitest';import{motionPresets}from'./motion';
describe('motion presets',()=>{it('defines the three spring tokens',()=>{expect(motionPresets.snappy).toEqual({stiffness:500,damping:38,mass:1});expect(motionPresets.smooth.stiffness).toBe(300);expect(motionPresets.gentle.damping).toBe(26)})});
