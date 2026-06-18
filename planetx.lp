#const n_sectors = 18.
#const dwarf = "dwarf". #const empty = "empty". #const planetx = "planetx".
#const asteroid = "asteroid". #const comet = "comet". #const cloud = "cloud".

sector(1..n_sectors).
option(dwarf; empty; planetx; asteroid; comet; cloud).
comet_location(1;2;3;5;7;11;13;17).

% utils
cw(S, 0, S) :- sector(S).
cw(S, 1, S+1) :- sector(S), S < n_sectors. cw(n_sectors, 1, 1).
cw(S1, N, S3) :- cw(S1, N-1, S2), cw(S2, 1, S3), N < n_sectors.

ccw(S1, N, S2) :- cw(S2, N, S1).


% Sector relationships
adjacent_sector(X,Y) :- cw(X, 1, Y). adjacent_sector(X,Y) :- ccw(X, 1, Y).

opposite_sector(X, X + n_sectors/2) :- sector(X), X <= n_sectors/2.
opposite_sector(X,Y) :- opposite_sector(Y, X).

% Placements
1{ at(S, O) : option(O) }1 :- sector(S), comet_location(S).
1{ at(S, O) : option(O), O != comet }1 :- sector(S), not comet_location(S).

% Cardinality 
1{at(S, planetx)  : sector(S)}1.
2{at(S, cloud)    : sector(S)}2.
2{at(S, comet)   : sector(S)}2.
4{at(S, asteroid) : sector(S)}4.
4{at(S, dwarf)    : sector(S)}4.
5{at(S, empty)    : sector(S)}5.

% celestial body relationships
:- at(S1, cloud),    ccw(S1, 1, S2), cw(S1, 1, S3), not at(S2, empty), not at(S3, empty).
:- at(S1, planetx),  adjacent_sector(S1, S2), at(S2, dwarf).
:- at(S1, asteroid), ccw(S1, 1, S2), cw(S1, 1, S3), not at(S2, asteroid), not at(S3, asteroid).

% Dwarf planets
1{dwarf_state(1..6)}1.
1{dwarf_range(S1): sector(S1)}1.

at(S1, dwarf) :- dwarf_range(S1).
at(S2, dwarf) :- dwarf_range(S1), cw(S1, 5, S2).

at(S2, dwarf) :- dwarf_state(1), dwarf_range(S1), cw(S1, 1, S2).
at(S2, dwarf) :- dwarf_state(1), dwarf_range(S1), cw(S1, 2, S2).

at(S2, dwarf) :- dwarf_state(2), dwarf_range(S1), cw(S1, 1, S2).
at(S2, dwarf) :- dwarf_state(2), dwarf_range(S1), cw(S1, 3, S2).

at(S2, dwarf) :- dwarf_state(3), dwarf_range(S1), cw(S1, 1, S2).
at(S2, dwarf) :- dwarf_state(3), dwarf_range(S1), cw(S1, 4, S2).

at(S2, dwarf) :- dwarf_state(4), dwarf_range(S1), cw(S1, 2, S2).
at(S2, dwarf) :- dwarf_state(4), dwarf_range(S1), cw(S1, 3, S2).

at(S2, dwarf) :- dwarf_state(5), dwarf_range(S1), cw(S1, 2, S2).
at(S2, dwarf) :- dwarf_state(5), dwarf_range(S1), cw(S1, 4, S2).

at(S2, dwarf) :- dwarf_state(6), dwarf_range(S1), cw(S1, 3, S2).
at(S2, dwarf) :- dwarf_state(6), dwarf_range(S1), cw(S1, 4, S2).


% Win guess
win_guess(S1, OL, OU) :- at(S1, planetx), at(S2, OL), at(S3, OU), ccw(S1, 1, S2), cw(S1, 1, S3).


% Information encoding

#defined survey/4.
{at(S, PLANET) : cw(S1, SECTOR_WIDTH, S2), cw(S1, N, S), N = 0..SECTOR_WIDTH} = X :- 
    survey(S1, S2, PLANET, X).

adjacent(O1, O2) :- at(S1, O1), at(S2, O2), adjacent_sector(S1, S2).

within_n(O1, O2, N) :- at(S1, O1), at(S2, O2), cw(S1, DIST, S2),  DIST = 1..N, N = 1..n_sectors/2.
within_n(O1, O2, N) :- at(S1, O1), at(S2, O2), ccw(S1, DIST, S2), DIST = 1..N, N = 1..n_sectors/2.

opposite(O1, O2) :- at(S1, O1), at(S2, O2), opposite_sector(S1, S2).

#defined target/2.
at(S, O) :- target(S, O), O != planetx. 
1{at(S, planetx) ; at(S, empty)}1 :- target(S, empty).

not_in_band_of(P, S) :- within_n(P, P, D), D > S, S=1..n_sectors/2.

consecutive(asteroid) :- at(S1, asteroid), at(S2, asteroid), at(S3, asteroid), cw(S1, 1, S2), cw(S2, 1, S3).
consecutive(cloud) :- adjacent(cloud, cloud).
consecutive(commet) :- adjacent(commet, commet).
consecutive(empty) :-
    at(S1, asteroid), at(S2, asteroid), at(S3, asteroid), at(S4, asteroid), at(S5, asteroid),
    cw(S1, 1, S2), cw(S2, 1, S3), cw(S3, 1, S4), cw(S4, 1, S5).
% dwarfs cannot be all adjacent, so they are not encoded




#show at/2.
#show win_guess/3.