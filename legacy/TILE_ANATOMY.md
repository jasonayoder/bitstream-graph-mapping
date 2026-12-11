# Logic tile anatomy (iCE40UP5K)

Every bit of the 16 x 54 logic tile belongs to at most one function:

- lcin: 167
- routing: 160
- track: 160
- lut: 128
- spandrv: 120
- unused: 57
- lccfg: 32
- global: 30
- colbuf: 8
- carry: 2

Local track muxes: 32 tracks, choices per track {16: 32}, of which local (own LC output or neighbour output): {5: 32}.
LC input muxes: 32 inputs; sources other than local tracks / carry: ['carry_in_mux'].
LUT cascade buffers (separate enable bit, share an LC input with the mux): [('lutff_0/lout', 'lutff_1/in_2', ['B2[50]']), ('lutff_1/lout', 'lutff_2/in_2', ['B4[50]']), ('lutff_2/lout', 'lutff_3/in_2', ['B6[50]']), ('lutff_3/lout', 'lutff_4/in_2', ['B8[50]']), ('lutff_4/lout', 'lutff_5/in_2', ['B10[50]']), ('lutff_5/lout', 'lutff_6/in_2', ['B12[50]']), ('lutff_6/lout', 'lutff_7/in_2', ['B14[50]'])]

## Random-genome test
- **Constrained local genome** (60 samples): genomes touching span wires or routing switches 0/60; local tracks fed from span wires 0/1593; decode differs between placements 0/60; contention inside one tile 0/60; contention when tiled 6x6 0/60
- **Raw random bits in LUT + LC + input-mux + track-mux bits** (60 samples): genomes touching span wires or routing switches 60/60; local tracks fed from span wires 642/990; decode differs between placements 0/60; contention inside one tile 50/60; contention when tiled 6x6 50/60
- **Raw random bits everywhere except clock setup** (60 samples): genomes touching span wires or routing switches 60/60; local tracks fed from span wires 621/911; decode differs between placements 0/60; contention inside one tile 60/60; contention when tiled 6x6 60/60
- **Thompson-mode genome** (60 samples): genomes touching span wires or routing switches 0/60; local tracks fed from span wires 0/1368; decode differs between placements 0/60; contention inside one tile 0/60; contention when tiled 6x6 0/60

## Thompson-mode check
- 200 random Thompson-mode genomes, decoded in a random interior tile: 0 with a DFF/carry/clock bit, a diagonal neighbour, a cascade or carry-in source
- Genome: 128 raw LUT bits; track genes with [3, 5] alleles (groups 0-1: own, top, bot, lft; groups 2-3: own, rgt); LC-input genes with [16, 17] alleles (15-16 local tracks + unconnected)
- Track sources picked: {'neigh_op_bot': 639, 'neigh_op_lft': 634, 'neigh_op_rgt': 1093, 'neigh_op_top': 622, 'own_lc': 1720}

Genome: {'free_bits': 160, 'track_genes': 32, 'track_alleles': 6, 'lcin_genes': 32, 'lcin_alleles': [17, 18], 'lcin_bits': 167, 'track_bits': 160, 'template_bits': 30, 'zero_bits': 282, 'colbuf_bits': 8}

## What neighbour inputs connect to at the edges
- `neigh_op_lft_0` in logic tile (10,15) -> neigh_op_top_0 of LOGIC tile (9, 14), neigh_op_bnr_0 of LOGIC tile (8, 16), neigh_op_rgt_0 of LOGIC tile (8, 15), neigh_op_tnr_0 of LOGIC tile (8, 14), neigh_op_bot_0 of LOGIC tile (9, 16), lutff_0/out of LOGIC tile (9, 15), neigh_op_tnl_0 of LOGIC tile (10, 14), neigh_op_bnl_0 of LOGIC tile (10, 16)
- `neigh_op_lft_0` in logic tile (1,15) -> nothing
- `neigh_op_rgt_0` in logic tile (24,15) -> nothing
- `neigh_op_rgt_0` in logic tile (5,15) -> neigh_op_bnl_0 of LOGIC tile (7, 16), neigh_op_top_0 of RAMT tile (6, 14), neigh_op_tnr_0 of LOGIC tile (5, 14), neigh_op_bot_0 of RAMT tile (6, 16), neigh_op_lft_0 of LOGIC tile (7, 15), neigh_op_tnl_0 of LOGIC tile (7, 14), neigh_op_bnr_0 of LOGIC tile (5, 16), ram/RDATA_15 of RAMB tile (6, 15)
- `neigh_op_lft_0` in logic tile (7,15) -> neigh_op_bnl_0 of LOGIC tile (7, 16), neigh_op_top_0 of RAMT tile (6, 14), neigh_op_tnr_0 of LOGIC tile (5, 14), neigh_op_bot_0 of RAMT tile (6, 16), neigh_op_tnl_0 of LOGIC tile (7, 14), neigh_op_bnr_0 of LOGIC tile (5, 16), neigh_op_rgt_0 of LOGIC tile (5, 15), ram/RDATA_15 of RAMB tile (6, 15)
- `neigh_op_top_0` in logic tile (10,30) -> io_0/D_IN_0 of IO tile (10, 31), neigh_op_tnr_4 of LOGIC tile (9, 30), neigh_op_tnr_0 of LOGIC tile (9, 30), neigh_op_tnl_4 of LOGIC tile (11, 30), neigh_op_tnl_0 of LOGIC tile (11, 30)
- `neigh_op_bot_0` in logic tile (10,1) -> neigh_op_bnr_0 of LOGIC tile (9, 1), io_0/D_IN_0 of IO tile (10, 0), neigh_op_bnl_0 of LOGIC tile (11, 1), neigh_op_bnl_4 of LOGIC tile (11, 1), neigh_op_bnr_4 of LOGIC tile (9, 1)
