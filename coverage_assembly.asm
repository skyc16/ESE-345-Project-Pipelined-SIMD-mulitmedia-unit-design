; Coverage test: all 25 instruction types, 49 instructions.
; Unused encoding fields are canonicalized for asm.py.
li r1, 0, 0x0003
li r1, 1, 0x0002
bcw r1, r1
li r2, 0, 0x0005
li r2, 1, 0x0004
bcw r2, r2
li r3, 0, 0x0007
li r3, 1, 0x0006
bcw r3, r3
nop
absdb r4, r1, r2
au r5, r1, r2
cnt1w r6, r1 ; original encoding 0x1818826
ahs r7, r1, r2
and r8, r1, r2
bcw r9, r1 ; original encoding 0x1830829
maxws r10, r1, r2
minws r11, r1, r2
mlhu r12, r1, r2
mlhcu r13, r1, 7
or r14, r1, r2
cntlz r15, r1 ; original encoding 0x186082F
rotw r16, r1, r2
sfwu r17, r1, r2
sfhs r18, r1, r2
simals r19, r1, r2, r3
simahs r20, r1, r2, r3
simsls r21, r1, r2, r3
simshs r22, r1, r2, r3
slmals r23, r1, r2, r3
slmahs r24, r1, r2, r3
slmsls r25, r1, r2, r3
slmshs r26, r1, r2, r3
li r27, 0, 0x0001
li r27, 1, 0x0002
li r27, 2, 0x0003
li r27, 3, 0x0004
li r27, 4, 0x0005
li r27, 5, 0x0006
li r27, 6, 0x0007
li r27, 7, 0x0008
li r27, 0, 0x1234
li r27, 0, 0x5678
au r28, r27, r27
li r29, 0, 0x0003
simals r30, r29, r29, r29
li r27, 0, 0x0009
mlhcu r31, r1, 27
nop ; original encoding 0x180001F
