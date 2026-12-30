# Geometry of a lunar graze

## The station prediction

During a graze, a star can disappear behind the Moon and return several times in a minute. Two nearby telescopes can record different sequences. Why should a small change of position on Earth matter for an object as far away as the Moon?

Consider the light that would reach one telescope from a point star. At any instant the problem is whether the Moon intercepts that light. As the Moon moves, the answer can change. A **contact** is a transition between the clear and hidden states. We will first derive the sequence for a known light path and an opaque body, then use it to predict [where to place telescopes](#from-the-shadow-plane-to-the-ground), assess [numerical and physical uncertainty](#how-reliable-is-a-contact-time) and interpret [recorded light](#illumination-and-the-recorded-signal).

### Why a smooth Moon gives at most one dark interval on a straight pass

Freeze the Moon at the instant light passes it. Place the origin at its centre and let $s$ be the unit vector from the telescope toward the star. For now take the light path to be straight. Backwards from the telescope at $x$, the ray consists of points $x+\ell s$ for $\ell\geq 0$.

The point nearest the centre has zero component along $s$. It therefore lies in the plane through the centre perpendicular to $s$, the **shadow plane**. Write $P_s$ for projection onto this plane. The ray intersects it at

$$
p=P_s x=x-(x\cdot s)s,\qquad \rho=\lVert p\rVert .
$$

Since the Moon lies ahead of the telescope, $\rho$ is the closest distance of the ray to the lunar centre. A sphere of radius $R_0$ hides the star for $\rho<R_0$. To see what that implies in time, take a straight track in this plane at constant speed $v>0$. At closest approach $t_*$ the velocity is perpendicular to the intercept vector, so

$$
\rho(t)^2=\rho_{\min}^2+v^2(t-t_*)^2 .
$$

If $\rho_{\min}<R_0$, the track cuts the disk in one chord. Its duration is $2\sqrt{R_0^2-\rho_{\min}^2}/v$. As the track moves outwards the duration tends to zero. At equality the ray touches the edge without a finite dark interval. Repeated disappearances on this pass require structure in the edge.

### From terrain to the edge of the shadow

Watts mapped the Moon's apparent edge from photographs at different viewing orientations. Herald and Gault used laser altimetry to search through depth for the greatest apparent radius at the observer's distance. Here we derive the corresponding boundary for parallel rays from a point star. [Watts (1963), *The Marginal Zone of the Moon*, digitized charts](https://cdsarc.cds.unistra.fr/viz-bin/ReadMe/VI/122?format=html) · [Herald & Gault, Lunar Occultation Archive, §8.5](https://vizier.cfa.harvard.edu/ftp/cats/VI/132C/doc.txt)

Every point on a line parallel to $s$ projects to the same point in the shadow plane. A ray meets the frozen Moon precisely when its intercept belongs to the projection of the solid Moon. This projection is the **silhouette**. To test a ray near the limb, we only need the outer edge, or **skyline**, in the radial direction $n=p/\rho$.

Slice the Moon with the plane containing the centre and the ray. In this slice $n$ points outwards across the shadow plane and $s$ points into depth toward the star. A surface point at angle $\beta$ from $n$ toward $s$ and distance $R(\beta)$ from the centre has coordinates

$$
\text{projected radius}=R(\beta)\cos\beta,\qquad
\text{depth}=R(\beta)\sin\beta .
$$

We model the Moon as filled from its centre to the surface in every direction. Each such radial segment projects to a segment starting at zero. Their union therefore has no radial gaps, even if several valleys and ridges overlap in projection. Label the direction $n$ around the limb by angle $\alpha$ and allow the view to change with reception time $t$. The outer endpoint is

$$
L(\alpha,t)=\max_{-\pi/2\leq\beta\leq\pi/2}
R(\alpha,\beta,t)\cos\beta .
$$

For a sphere, the maximum occurs at zero depth and gives $R_0$. A ridge away from zero depth wins only if its greater radius compensates for the projection factor. Two ridges can give the same maximum. Thus a timing can constrain the outline even when the depth of the blocking ridge is ambiguous.

### Reading a sequence of contacts

The ray moves both around the limb and radially across it. Following its own angle $\alpha(t)$ gives the **signed clearance**

$$
C(t)=\rho(t)-L(\alpha(t),t).
$$

A positive value puts the star in the clear. A crossing into negative clearance is a disappearance (D), and a crossing back is a reappearance (R). A D followed by an R bounds a dark interval. An R followed by a D bounds a flash. If a calculation starts or ends while the star is hidden, the window edge supplies a limit on the duration and carries no contact identification.

The station plot holds the stellar ray at zero and draws the **skyline above the ray**, $H=L-\rho=-C$. A ridge above zero hides the star. A valley below zero lets the light through. This explains the opposite signs on a field sheet and in a reduction, which measures clearance at the observed time. The smooth sphere would trace $R_0-\rho(t)$ on the same plot. Subtracting that curve isolates projected relief above the sphere.

### When does a pair disappear?

Suppose a small change in an input changes the clearance at a contact time $t_c$ by $\delta C$. At a regular crossing the slope $\dot C(t_c)$ is nonzero. Expanding the new contact equation about the old root gives

$$
0\simeq \delta C+\dot C(t_c)\,\delta t,
\qquad \delta t\simeq -\frac{\delta C}{\dot C(t_c)} .
$$

Raising the outline reduces clearance. On a descending crossing the disappearance moves earlier, and on an ascending crossing the reappearance moves later. The same change in height can have very different timing effects at a steep and a shallow crossing.

At a smooth grazing minimum the slope vanishes. Let $t_0$ denote the minimum and $a=\ddot C(t_0)>0$ its curvature. If the minimum lies a small distance $h$ inside the outline, the leading terms give

$$
C(t)\simeq -h+\tfrac12 a(t-t_0)^2,
\qquad t_R-t_D\simeq 2\sqrt{2h/a}.
$$

At $h=0$ the two crossings merge into a touch. A further outward displacement leaves the star clear throughout this neighbourhood. Applying the same argument to $-C$ describes the loss of a bright interval. If the blocking ridge changes, the envelope may have a corner and even the quadratic approximation can fail.

This gives a second use for the profile. A complete flash of peak clearance $\max C$ closes under a uniform outward skyline displacement of that size. The corresponding measure for a dip is its peak penetration $-\min C$. Duration describes the time available to record the feature. Peak separation describes its sensitivity to a displacement. Neither alone determines the recorded brightness.

## Position, direction and epoch

The construction above needs two things at each time, the ray in space and the Moon as seen along that ray. The telescope moves with the Earth, the star has an apparent motion and the Moon moves during the flight of the light. The time stamp on a recording identifies **reception at the telescope**. Evaluating everything at that time would put the Moon in the wrong place.

### From the station to the moving Moon

Use positions relative to the Solar System barycentre, with axes aligned with the International Celestial Reference Frame. The [station calculation](../limbward/geometry.py) uses UTC for the labels, UT1 for Earth rotation and barycentric dynamical time (TDB) for ephemeris arguments. Time differences in the light-path equations are on the ephemeris time scale.

Call the position of the telescope aperture $O(t)$. Start with east longitude, geodetic latitude and height above the WGS84 ellipsoid. The [IERS transformation](https://iers-conventions.obspm.fr/content/chapter5/icc5.pdf) accounts for polar motion, Earth rotation, precession and nutation. Limbward approximates the barycentric site by adding the resulting geocentric celestial offset to the Earth's position in the [JPL DE440 ephemeris](https://doi.org/10.3847/1538-3881/abd414). It uses the DE440s kernel for the Earth, Moon and Sun.

Propagate the catalogue position to the event epoch. For a finite stellar distance, propagation uses space motion. Subtract $O(t)$ from the propagated barycentric star position and normalize to include observer parallax. A direction-only solution uses angular proper motion and omits parallax. Call the resulting vacuum direction before gravitational bending $s_0$.

Let $M$ be the lunar centre, $K$ the filled body in lunar coordinates and $B$ the rotation from those coordinates to celestial axes. For the Lunar Orbiter Laser Altimeter (LOLA) mean-Earth grids, the [NAIF frame definitions](https://naif.jpl.nasa.gov/pub/naif/generic_kernels/fk/satellites/moon_de440_250416.tf) give the DE440 realization as `MOON_ME_DE440_ME421`. Rotation changes which body-fixed meridian contributes to the outline.

A photon received at $t$ passed a point a distance $\ell$ back along a straight ray at $t_\ell=t-\ell/c$, where $c$ is the speed of light. Transforming that point into lunar coordinates gives the moving-body test. The ray intersects the Moon if some $\ell>0$ satisfies

$$
 B(t_\ell)^T\{O(t)+\ell s_0-M(t_\ell)\}\in K .
$$

Evaluating a different body position at each depth would prevent a single projection of the frozen surface. Limbward uses the [centre light time](https://naif.jpl.nasa.gov/pub/naif/toolkit_docs/C/req/abcorr.html) for the entire depth search. It solves $c(t-t_m)=\lVert M(t_m)-O(t)\rVert$ and evaluates both $M$ and $B$ at $t_m$. The earlier projection now applies with $x=O(t)-M(t_m)$.

The remaining error depends on depth. Put $D=c(t-t_m)$. A point at distance $\ell$ is evaluated at a time differing by $(\ell-D)/c$ from its passage epoch. A bound on its displacement is the absolute time difference times an upper bound on the sum of barycentric translation speed and rotation speed at that radius. For uniform translation with velocity $v_M$, expanding $M(t_\ell)$ about $t_m$ gives the relative direction $s_0+v_M/c$ before normalization, anchored at $O+Ds_0-M(t_m)$. This supplies a [test of the approximation](https://github.com/jordens/limbward/blob/main/benchmarks/observations.md#spica) at particular apertures.

### Which bending changes a contact?

At a geometric contact the star and the adjacent limb share a ray into the aperture. A telescope rotation, observer aberration or common refraction of that direction preserves their coincidence. The recording measures flux against reception time. Back-tracing the stellar ray through the atmosphere selects its path above the air. Relative to the vacuum ray through the same aperture, this path is displaced toward the projected zenith. A timing shift can result even with perfect telescope tracking. One contact alone cannot separate that shift from a stellar-position or skyline error. [Labriji et al. (2022), atmospheric ray displacement](https://arxiv.org/abs/2203.03459)

Limbward represents solar bending by an effective direction $s$ and atmospheric displacement by a transverse vector $d$. For the fixed aperture the corrected intercept is

$$
p=P_s\{O(t)-M(t_m)\}+d.
$$

The [bending calculations](#physical-corrections-to-the-ray) below explain how the two terms are obtained. Their purpose here is to fix a particular path through the shadow plane.

### Reading a ray displacement

Use the local unit vectors $n=p/|p|$ (outward) and $q=s\times n$ (clockwise). Looking starward with celestial north up and east left, $q$ points right at the top of the limb. Thus a transverse displacement $d$ has components $d\cdot n$ outward and $d\cdot q$ clockwise. Position angle increases eastward from celestial north, counterclockwise in this view. The report’s along-scan axis instead increases with reception time and can run either way around the limb.

A radial shift changes the ray radius directly. A clockwise shift changes which part of the outline the ray samples. If $\theta$ increases clockwise in radians, a small transverse translation $\delta p$ at fixed direction gives $\delta\theta=(\delta p\cdot q)/\rho$. Substitution in the clearance gives

$$
\delta C=n\cdot\delta p-\frac{\partial L}{\partial\theta}
\frac{q\cdot\delta p}{\rho}.
$$

The second term vanishes on a locally level outline. On a slope even a purely tangential displacement can move a contact. The calculation requires a local derivative, which need not exist where ridges exchange dominance.

Compare rays in the same plane. For another unit direction $u$, the displacement from the aperture to that plane along $u$ is $u[(M-O)\cdot s]/(u\cdot s)$. Moving the reference centre from reception to lunar passage changes the Moon-relative intercept by $P_s(M_{\mathrm{reception}}-M_{\mathrm{passage}})$. The reported ray corrections are **adopted minus baseline** in outward and clockwise metres at the selected station's closest approach. The full numerical report stores them in `ray_shifts_m`. A ground offset instead measures a displacement along a named terrestrial axis.

## From the shadow plane to the ground

Two telescopes looking at the same distant star receive nearly parallel rays. Moving one telescope across those rays moves its intercept almost metre for metre. Moving it along the rays leaves the intercept fixed. The ground beneath the telescope is generally inclined to the shadow plane, so the direction of a move matters.

Let $e_E,e_N,u$ be local east, north and geodetic up, expressed on the celestial axes. Write $\delta g=(\delta E,\delta N)^T$ for a horizontal displacement and $\delta h$ for a change in ellipsoidal height. Holding reception time, lunar passage epoch, direction and atmospheric displacement fixed, projection gives

$$
\delta p=J\delta g+(P_s u)\delta h,\qquad J=P_s[e_E,e_N].
$$

Writing $w=(s\cdot e_E,s\cdot e_N)^T$ gives $J^TJ=I-ww^T$. The horizontal direction perpendicular to the stellar azimuth projects at full scale, the direction along the azimuth at $|s\cdot u|=|\sin a|$, where $a$ is the geometric stellar altitude. Ground distances along the latter direction are increasingly sensitive to shadow error near the horizon.

To hold $p$ fixed, a site's total displacement must be parallel to $s$. Raising the instrument by $\delta h$ therefore requires the horizontal compensation
$\delta g=\delta h\,w/(s\cdot u)$. For a raised instrument this points **toward the star** and has magnitude $\delta h\cot a$ above the horizon. For ground height $h(g)$, the derivative becomes $J+(P_s u)\nabla h^T$. The height in the station vector is ellipsoidal. A German DHHN2016 normal height converts as $h=H^N+\zeta$ before adding instrument height. [BKG height conversion](https://gibs.bkg.bund.de/geoid/gserlaeuter_g.php)

### Mean-limb geometry

Downes used Bessel’s elements to predict the times and limb positions of disappearance and reappearance for a specified observer. Limbward uses the smooth limb to locate the grazing limit, then solves for individual contacts against terrain at each aperture. [Bessel (1828), *Ueber die Vorausberechnung der Sternbedeckungen*](https://ui.adsabs.harvard.edu/abs/1828AN......7....1B/abstract) · [Downes, *Occultations of Planets and Stars by the Moon during the Year 1853*, “Prediction of Occultations”](https://repository.si.edu/server/api/core/bitstreams/8b496b1d-f052-4731-a04d-bff956bda5fc/content#page=29)

At a fixed ellipsoidal aperture height the **mean-limb graze limit** joins sites where the closest ray just touches the reference sphere of radius $R_0=1\,737\,400$ m. At a smooth interior minimum the range has zero time derivative. For a given epoch $T$ we therefore seek sites $g$ on the appropriate branch satisfying

$$
\rho(g,T)=R_0,\qquad p(g,T)\cdot\partial_t p(g,T)=0 .
$$

The time at a point on the limit is the local closest approach, often called central graze. Actual disappearances and reappearances can lie on either side of it. The regional calendar locates a stretch of this limit. To distribute instruments we need a direction **across** it.

Define $F(g)=\min_t |p(g,t)|-R_0$. At a unique smooth interior minimum $t_0$, the time derivative of the radius vanishes. A change of site shifts $t_0$, but that shift makes no first-order contribution to the minimum radius. The horizontal gradient is therefore $(\partial_g p)^T n$ at $t_0$. In the frozen geometry above this reduces to $J^T n$.

Moving the aperture also changes the lunar light time and atmospheric displacement. To include these effects, Limbward recomputes the ray at the same UTC after one-metre steps east and north. The resulting gradient points outwards across the smooth limit at right angles. At equal ellipsoidal height this direction gives the greatest first-order change in closest approach per metre walked. The suggested array follows that direction locally. At the actual sites, ground elevation and instrument height enter each new prediction.

### The shared silhouette

A **transect** is a local line across the grazing track. Nearby sites scan similar terrain at slightly different times. To transfer an outline between them we need a coordinate on the Moon. The **axis angle** $\alpha$ runs eastward from projected lunar north. The **position angle** uses celestial north instead.

Let $n_b=B^T n$ be the radial direction in the lunar digital elevation model (DEM) frame, $s_b=B^Ts$ the starward unit vector and $k$ lunar north. In the plane perpendicular to $s_b$, projected north $k-(k\cdot s_b)s_b$ and east $k\times s_b$ have equal lengths. The lunar axis angle is therefore $\alpha=\operatorname{atan2}(n_b\cdot(k\times s_b),n_b\cdot k)$. Unwrap along each station's track. On a monotone scan equal angle intervals have equal width on the limb plot. For a reversing reference scan the profile follows reception time. The timeline always uses each station’s own reception UTC.

In lunar coordinates the projection of the frozen body is $P_u K$, where $u=B(t_m)^Ts$. Stations with the same body-fixed starward direction therefore share the entire silhouette, up to a change of plotting basis. Translating an aperture changes its ray intercept. When two stations reach the same axis angle at different times, lunar rotation generally gives them different $u$. Foreshortening then depends on crest depth, and a different ridge can form the envelope. A single 2-D outline omits the depths and hidden terrain needed to reconstruct that new view. Differential passage time and the finite-distance stellar direction also enter $u$. For baseline $b$ and stellar distance $d_\star$, differential stellar parallax displaces the ray by order $Db/d_\star$ at lunar range $D$.

For a small tilt in the depth meridian, differentiating $R\cos\beta$ at fixed terrain point gives a change of magnitude $|z\,\delta\beta|$ where $z=R\sin\beta$. At a depth of 100 km a tilt of one arcsecond gives about 0.48 m. A tilt across the meridian also samples adjacent terrain. This is why a shared outline is useful for placement while final predictions use the terrain at each aperture.

### The distance–time diagram

Place elapsed time along one axis and signed transect distance $x$ along the other. The dark region consists of points where $C(t,x)<0$. A horizontal line at a station's distance cuts this region into the predicted dark intervals. To estimate its boundary from one reference profile, follow a fixed lunar angle as the site moves.

A displacement $x$ from the reference site changes the arrival time at that angle by approximately $\tau x$. The first-order change in angle must vanish, so $\partial_x\alpha+\tau\partial_t\alpha=0$. Along this path the radial rate per metre of ground displacement is $K_\rho$. For a common outline at that angle the displaced ray must cover the original height difference $L-\rho$. Hence

$$
\tau=-\frac{\partial_x\alpha}{\partial_t\alpha},\qquad
K_\rho=\partial_x\rho+\tau\partial_t\rho,\qquad
x\simeq\frac{L-\rho}{K_\rho}.
$$

The boundary point $(t+\tau x,x)$ is first order in displacement and assumes a common skyline at matched angle. More generally the denominator is $K_\rho-(\partial_x+\tau\partial_t)L$, with the derivative taken along constant $\alpha$. The placement estimate neglects this viewing-dependent derivative. For a reversing scan or poorly conditioned matched-angle scale [the projection](../limbward/transect.py) uses a fixed-time radial estimate. The curve counts crossings on the constant-height transect. Each station marker uses its actual aperture and observing window.

The shaded regional strip interpolates the widest connected range meeting the chosen crossing threshold on each sampled transect. A road crossing the strip offers a candidate site. Its exact height and local sequence still require a station calculation.

### Combining stations on a limb profile

At reception time $t_i$, station $i$ samples limb angle $\alpha_i(t_i)$.
Aligning that contact with the selected station’s skyline assigns it the scan
coordinate $t_0(\alpha_i(t_i))$, wherever the selected scan has a unique
inverse. Its predicted UTC still comes from station $i$’s own clearance root.

The transect export uses ground offset for both the distance–time diagram and its count curve. In the selected station's limb plot the vertical coordinate is projected height. Write $H_0(t)=L_0(t)-\rho_0(t)$. Its count panel gives the crossings of $H_0(t)=h$ for constant trial height $h$ within the plotted scan. A tangency is a boundary between count levels. At a matching axis angle, station $i$ scans at time $t_i$ and its ray lies at $h_i(t)=\rho_i(t_i)-\rho_0(t)$. The actual contact equation is $H_0(t)-h_i(t)+[L_i(t_i)-L_0(t)]=0$. Thus a station's count can differ from a horizontal-cut count through both ray-height variation and a change of silhouette. The dashed cuts show the first effect on their common angular coverage. The station labels use both effects over each station’s own window.

The shared skyline note compares each other station's predicted contact height with the selected skyline interpolated at the same axis angle. It reports the largest absolute difference within their common coverage. This measures agreement at the sampled contacts and includes interpolation in the plotted tracks and skyline. A bound between contacts would require comparing the two envelopes throughout the common scan.

## Computing the skyline and the crossings

The geometry poses two different numerical problems. At each instant we must find a maximum through depth. Across instants we must find every change of state. Improving one calculation cannot recover information missing from the other.

### What surface does the grid define?

A digital elevation model (DEM) gives samples of the surface. Projecting only the sample centres would miss a maximum between them. Even a sphere of radius $R_0$ would appear too small if the nearest centre were at a depth angle $\delta$ from tangency. Its projected radius would be $R_0\cos\delta$.

Limbward treats pixel centres as elevation nodes and interpolates between the four neighbours of each point. On each patch the bilinear height is a convex combination of the corner values. This reproduces a planar slope and joins neighbouring patches continuously. It does not reconstruct relief below the grid scale. For a polar grid the interpolation takes place in native map metres. The global preview uses longitude and latitude. [Barker et al. on the adjusted polar grids](https://doi.org/10.1016/j.pss.2020.105119) describe how the observations constrain the gridded surface.

To evaluate the maximum we need the radial direction in the grid's frame. With $n_b$ and $s_b$ as above, the unit direction along a depth meridian is $u(\beta)=n_b\cos\beta+s_b\sin\beta$. Write $R(u)=R_0+h(u)$ for the reconstructed surface radius. The value at $\beta=0$ gives an attained projected radius $A$. If the surface is bounded above by $R_{\max}$, no angle with $R_{\max}\cos\beta<A$ can improve it. This confines the search to $|\beta|\leq\arccos(A/R_{\max})$. A crop must cover all potentially contributing patches. Missing heights cannot be assumed low.

### Bounding a maximum between grid lines

Partition the meridian at the interpolation boundaries and at zero depth. In one interval of angular width $w$ let $m$ be its midpoint and $\beta_*$ its point nearest zero. Let $h_{\max}$ be the highest corner of its patch. If the height gradient in map coordinates is bounded by $G$ and map distance per radian by $V$, the height anywhere in the interval exceeds the midpoint height by at most $GVw/2$. Both this estimate and the highest corner bound the height. The projected radius therefore satisfies

$$
R(u(\beta))\cos\beta
\leq \left[R_0+\min\left(h_{\max},h(u(m))+GVw/2\right)\right]\cos\beta_* .
$$

For a bilinear patch each partial derivative varies linearly across the patch. Bound its magnitude by the larger of the slopes on the two parallel edges, then combine the two derivative bounds in quadrature. The remaining scale factor depends on the map projection.

**Polar terrain.** For hemisphere $k=+1$ north or $-1$ south, the stereographic coordinates are $(X,Y)=2R_0(u_y,-ku_x)/(1+ku_z)$, with $R_0=1\,737\,400$ m. A column at $X=2R_0 e$ lies in the plane $u_y-keu_z=e$. For a row replace $u_y$ by $-ku_x$ and use $e=Y/(2R_0)$. Intersecting these planes with the meridian locates the patch boundaries. The projection speed is $2R_0/(1+ku_z)$. Since $u$ moves at unit speed, $|u_z(\beta)-u_z(0)|\leq|\beta|$. In a band of half-width $b$ we can use $V=2R_0/(1+ku_z(0)-b)$ when the denominator is positive.

The polar search uses an outer radius of 1,750 km, above the [published lunar high point](https://lroc.im-ldi.com/images/249). It first applies the corner bound to whole blocks of patches. A block whose best possible projection falls below an attained radius cannot contain a better crest. Only the remaining blocks need individual patch tests.

**Global terrain.** In cylindrical coordinates the column at longitude $\lambda$ has normal $n_\lambda=(-\sin\lambda,\cos\lambda,0)$. Solve $u(\beta)\cdot n_\lambda=0$ on the appropriate meridian and $u_z(\beta)=\sin\phi$ for latitude $\phi$. Longitude wraps. At each pole the height is the mean of the nearest latitude ring, so the longitude variation tapers to zero in the last half cell. [LOLA grid registration](https://ode.rsl.wustl.edu/moon/pagehelp/Content/Missions_Instruments/LRO/LOLA/GDR/GDRDEM.htm)

To express the gradient per radian of arc, divide the longitude derivative by the smallest sine of colatitude in the patch. In a polar cap use the sine at its outer ring, since the longitude derivative decreases linearly toward the pole. With that metric the meridian has unit speed.

**Stopping rule.** Shubert showed how a bound on the rate of change can bracket a global maximum on an interval. Here the bilinear patch slopes and projection supply the upper bound above, and midpoint evaluations give attained radii. The [terrain solver](../limbward/terrain.py) bisects intervals whose upper bounds exceed the largest attained value by more than 0.25 m. At termination the returned value lies within 0.25 m of the maximum of the reconstructed surface, up to floating-point rounding. DEM error, subpixel relief and time sampling enter separately. [Shubert (1972), bounded one-dimensional maximization](https://doi.org/10.1137/0709036)

If two radius reconstructions differ by at most $\epsilon$ throughout the contributing sector, their envelopes differ by at most $\epsilon$. Multiplication by $\cos\beta$ and taking a maximum both preserve the uniform bound. A slope bound $G$ and footprint diameter $a$ bound the departure from a true area mean by $Ga$. Real LOLA pixels combine binned and interpolated measurements. Their physical error needs independent evidence. Subpixel ridges can create real contacts absent from the model.

### What does the time grid resolve?

Each station's scan centres on its own closest approach. Between successive samples $(t_i,C_i)$ and $(t_{i+1},C_{i+1})$ the [contact solver](../limbward/clearance.py) interpolates clearance linearly. For opposite signs, solving for zero gives

$$
t_c=t_i+(t_{i+1}-t_i)\frac{C_i}{C_i-C_{i+1}} .
$$

An exact zero at a knot belongs to both adjoining segments. If both neighbours are hidden, that single zero does not create a flash. When the window begins or ends inside a dark interval the endpoint stays flagged as clipped. The solver converts station times to seconds from the common project epoch only after establishing the local sequence.

Equal signs at the two samples guarantee a constant state for the linear interpolant. The physical track might have crossed the outline twice. For a smooth clearance curve on a time interval of half-width $w$, a sufficient exclusion test would be $|C(t_{\mathrm{mid}})|>w\sup|\dot C|$, with additional margin for uncertainty in the midpoint value. This follows by bounding the change from the midpoint to either end. The grid alone supplies no such derivative bound.

Limbward instead repeats the crossing calculation on a coarser subset retaining both ends. Away from exact zeros, every coarse dark run retains a dark sample, and the intervening bright samples persist. Equal run counts therefore permit ordered endpoint comparisons. An excursion between fine samples can still escape both grids. The comparison measures sensitivity to the sampling step. Decimal places on a time stamp describe how the result is displayed.

## How reliable is a contact time?

The spatial stopping rule refers to the adopted surface and the time-grid check refers to its sampled crossings. To estimate the effect of uncertain physical inputs we must return to the crossing equation.

Let $b$ be a vector of input parameters with covariance $\Sigma_b$. At a regular contact let $C_b$ be the row of clearance derivatives with respect to those inputs at fixed time, and $C_t$ the time derivative along the track. Linearization gives the time response $g=-C_b/C_t$. The [first-order law of uncertainty propagation](https://www.bipm.org/documents/20126/2071204/JCGM_100_2008_E.pdf/cb0ef43f-baa5-11cf-3f85-4dcd86f77bd6#page=33) then gives

$$
\sigma_t^2\simeq g\Sigma_b g^T,\qquad
\sigma_{t_2-t_1}^2\simeq(g_2-g_1)\Sigma_b(g_2-g_1)^T .
$$

A common time translation cancels from the duration. A common shift of the star across a ridge may instead move the two endpoints in opposite directions. Combining separate standard errors as though the endpoints were independent loses that distinction.

### Aperture positioning sensitivity

Use local east, north and ellipsoidal up displacements in metres for the three site parameters. The response is in seconds per metre. The field sheet gives the outward and clockwise ray displacement per metre of each site displacement at closest approach. These coefficients describe the ray. To estimate a contact shift one also needs the local slope and crossing rate at that contact. The exported radial rate is skyline rise relative to the ray, $-C_t$, positive at a regular disappearance.

For a centred isotropic horizontal position error with horizontal root mean square (RMS) $h=\sqrt{\sigma_E^2+\sigma_N^2}$, vertical standard deviation $v$, and independent vertical error, $\Sigma_b=\operatorname{diag}(h^2/2,h^2/2,v^2)$. Receiver confidence radii require their stated confidence convention. HDOP and VDOP scale a ranging-error model and are dimensionless. [ESA positioning error definitions](https://gssc.esa.int/navipedia/index.php/Positioning_Error)

The Earth orientation note uses the errors published for the UTC day of closest approach. UT1 error in seconds maps to east–west aperture displacement through Earth's angular speed times distance from the rotation axis. The two polar-motion components use their respective terrestrial rotation axes. These are daily source uncertainties. Temporal interpolation and a contact's local crossing geometry are separate operations. [Astropy IERS tables](https://docs.astropy.org/en/stable/utils/iers.html)

### Uncertainty on the stellar cut

Errors in the adopted stellar position shift the ray across the entire array. A common basis for those errors lets us compare two stations or two times without counting the same uncertainty twice. Use the five catalogue parameters in the order right ascension on the tangent plane (RA*, positive east), declination (Dec), parallax, proper motion in RA*, proper motion in Dec. Event fields `astrometry_errors` and `astrometry_correlations` carry the five standard errors (mas and mas/yr) and the upper triangle of their correlation matrix in row order. Here mas denotes milliarcseconds. Gaia DR3 inherits EDR3 astrometry. Using binaries and open clusters, Cantat-Gaudin & Brandt measured a magnitude-dependent proper-motion bias reaching 80 μas/yr for G = 11–13. A bias of that size sustained for ten years displaces the ray by about 1.5 m at mean lunar range. This systematic lies outside the propagated formal covariance. [Cantat-Gaudin & Brandt (2021), bright-source frame rotation](https://arxiv.org/abs/2103.07432) · [Gaia DR3 release documentation](https://gea.esac.esa.int/archive/documentation/GDR3/index.html) · [Gaia archive column definitions](https://gea.esac.esa.int/archive/documentation/GDR3/Gaia_archive/chap_datamodel/sec_dm_main_source_catalogue/ssec_dm_gaia_source.html)

To first order, propagate angular position by adding elapsed years times proper motion and subtracting the observer's projected barycentric position in au times parallax. Multiply by the station–Moon separation along the ray to obtain a shadow-plane displacement. This short-baseline differential uses a fixed catalogue tangent basis and neglects perspective acceleration in the uncertainty propagation. The nominal finite-distance solution propagates space motion separately. [Gaia epoch propagation and covariance, §4.1.7](https://gea.esac.esa.int/archive/documentation/GDR3/Data_processing/chap_cu3ast/sec_cu3ast_intro/ssec_cu3ast_intro_tansforms.html)

Write the displacement as radial and tangential components $a_r,a_t$, with corresponding nominal ray velocities $v_r,v_t$. The displaced ray samples the neighbouring profile time $t+\tau$, where $\tau=a_t/v_t$. Its height above the zero cut at that abscissa is $y=a_r-v_r\tau$. The field sheet reports the largest marginal standard deviation of $y$ over the scan. The local translation assumes a stationary limb over the small equivalent time shift. The condition fails if tangential motion stalls. The implementation then omits this estimate.

For plotted relief $H(t)$, the contact equation is $H(t+\tau)=y$. Linearizing about the nominal root gives a reception-time displacement of $y/H'-\tau$. Both terms use the same five catalogue modes, formed from the symmetric square root of the correlation matrix and the individual errors. Subtract the D response from the R response **before** taking a norm for duration. Saved predictions include the two signed mode vectors per pair (`stellar_contact_modes_s`), so station differences can use the same arithmetic. A contact response is exported only when the linear relief agrees to 25% on both flanks over three vertical-error timing scales or one sample, whichever is larger. This is a local linearity check. A disappearing contact pair calls for a different description.

### Uncertainty in the blocking ridge

Physical terrain uncertainty belongs on the upper lunar outline. NASA supplies a height-error grid, but ridge selection takes a maximum over spatially correlated heights. A calibrated terrain ribbon requires a joint error model across contributing patches. [NASA adjusted polar products](https://pgda.gsfc.nasa.gov/products/90)

For projected clearance $C(t)$ and outward skyline shift $h$, the displaced contact solves $C(t)=h$. The infinitesimal response at a simple crossing is $dt/dh=1/C'(t)$. To obtain a finite timing scale, evaluate the attaining crest at the contact epoch. Its projected radius $L$ and signed depth $z$ give $\cos\beta=L/\sqrt{L^2+z^2}$. Read the containing native cell's radial height root mean square (RMS) error $e$ and solve $C(t)=\pm e\cos\beta$ on the adjacent monotone portions of the sampled clearance curve. The prediction records the larger absolute shift in seconds for each matched contact. The footer gives their range across the array. A turn before either level is reached flags a possible change in contact count. The window boundary limits estimates near the start and end.

Barker et al. fit RMS height errors from simulated DEMs as a function of effective resolution, separately for each pixel scale. The reference is the true **pixel-average** height. An unresolved summit can rise above that average. The timing calculation assumes a locally coherent displacement of the nominal crest. Competing ridges can exchange dominance. A terrain uncertainty for duration would require the joint errors of the disappearance and reappearance crests. [Barker et al. (2023), §3](https://doi.org/10.3847/PSJ/acf3e1)

A correction applied to the nominal prediction, a trial displacement and a statistical uncertainty answer different questions. In particular, when a trial creates or destroys a contact pair it no longer makes sense to quote a timing shift for both contacts. Report whether the interval survives, its duration and its peak separation under the same change to the shared inputs.

## Illumination and the recorded signal

A calculation can reproduce the geometry of a bright interval and still leave its detectability uncertain. The shadow has a diffraction pattern, the camera integrates light over a finite exposure and the lunar surface contributes background. These effects enter at different stages of interpreting a recording.

### From geometric clearance to brightness

MacMahon proposed timing a star’s disappearance to measure its diameter. Eddington calculated that even a point source fades over a finite time through lunar-limb diffraction. Diameter information survives in the fringe shape, averaged over exposure, pupil and passband. In three occultations of Aldebaran, the extended stellar disk washed out most fringes. The light curves constrained the diameter but could not also determine the local limb slope from the fringe rate. [MacMahon (1908), diameter proposal](https://doi.org/10.1093/mnras/69.2.126) · [Eddington (1909), diffraction calculation](https://doi.org/10.1093/mnras/69.3.178) · [Richichi et al., Aldebaran observations and rate fits, §3](https://academic.oup.com/mnras/article/464/1/231/2194696)

At a locally straight opaque edge use signed perpendicular distance $x$, positive on the clear side. For a monochromatic point source the normalized intensity is $I=[(1/2+C_F(u))^2+(1/2+S_F(u))^2]/2$, with cosine and sine Fresnel integrals evaluated at $u=x/F$ and $F=\sqrt{\lambda D/2}$. At 550 nm and a lunar range of 384,400 km, one Fresnel length is 10.3 m (5.5 mas). The geometric contact has one quarter of the unobstructed intensity.

For a polar outline $r=L(\alpha)$, radial clearance converts locally to normal distance by the factor $[1+(L'/L)^2]^{-1/2}$. At a regular crossing the fringe timescale is $F/|\dot x|$. A tangency requires the curved trajectory. A ridge switch, another nearby edge or curvature on the Fresnel scale can require propagation from the two-dimensional projected aperture. Independently applying a straight-edge fringe to every D and R can give a fictitious intervening plateau. [Richichi & Glindemann (2012), diffraction at an irregular lunar limb](https://doi.org/10.1051/0004-6361/201118476)

The same-angle point on the skyline is one candidate for the nearest edge. Its radial separation therefore bounds the shortest projected distance from above, even at a ridge switch. The contact table marks a complete bright or dark interval when its largest sampled radial separation is below one Fresnel length at 550 nm. A clipped interval supplies only a lower bound on that maximum. A larger radial separation can still lie close to a steep edge.

An exposure averages the diffraction pattern as it moves across the telescope. To assess how much detail survives, compare the stellar angular diameter with $F/D$ and the projected exposure smear $|\dot x|t_{\mathrm{exp}}/D$. For a double star crossing the same locally straight edge, the time delay measures the component separation projected on the edge normal once the normal speed is known. Richichi et al. measured projected separations down to 7.5 mas in a near-infrared lunar occultation survey. The two intensities add with their passband fluxes. A large separation can move the second track to a different ridge and calls for its own geometric prediction. A photocentre orbit alone supplies neither the two luminous tracks nor their flux ratio. Gaia non-single-star solutions and published double-star measurements can flag targets during event preparation. The renormalised unit weight error (RUWE) measures astrometric fit quality and catalogue selection limits the completeness of a multiplicity check. [Richichi et al. (2011), 184 lunar occultations](https://arxiv.org/abs/1105.4816) · [Gaia input selection](https://gea.esac.esa.int/archive/documentation/GDR3/Data_analysis/chap_cu4nss/sec_cu4nss_intro/ssec_cu4nss_intro_inputfiltering.html) · [Gaia NSS caveats](https://gea.esac.esa.int/archive/documentation/GDR3/Data_analysis/chap_cu4nss/sec_cu4nss_combined/sec_cu4nss_combined_caveat.html)

For a flagged pair, WDS gives component identifiers, measured epochs, separations and position angles. An orbit from ORB6 can supply an event-epoch prediction. For a stellar disk, JMDC distinguishes measured uniform-disk and limb-darkened diameters. Use the observing band and preserve the measurement uncertainty. [Washington Double Star Catalog](https://crf.usno.navy.mil/wdstext) · [ORB6](https://crf.usno.navy.mil/wds-orb6) · [JMDC](https://cdsarc.cds.unistra.fr/viz-bin/ReadMe/II/345?format=html)

### Glare, detection and angular resolution

The fraction of the Moon illuminated tells little about the background next to a particular star. At closest approach the spherical illuminated fraction is $(1+\hat S\cdot\hat O_m)/2$, where $S$ and $O_m$ point from the lunar centre to the Sun and the observer and hats denote unit vectors. To locate the light relative to the star we need the terminator, the boundary between the sunlit surface and the night side. [USNO lunar phase](https://aa.usno.navy.mil/faq/moon_phases)

For a surface point $q$, the terminator on a smooth sphere of radius $R$ satisfies $q\cdot S=R^2$. Its visible arc satisfies $q\cdot O_m\ge R^2$. The report gives the minimum apparent angular separation from the apparent limb at the graze position angle to this illuminated region, including arc endpoints. A sunlit tangent has zero gap. Published graze predictions also report **cusp angle**, measured around the limb from a cusp to the graze point. The glare estimate uses the shortest angular distance on the sky. [RASNZ guide to graze predictions](https://www.occultations.org.nz/graze/grazplan.htm)

The field sheet gives the angular gap to the sunlit surface. The background reaching the stellar aperture also depends on atmospheric and instrumental scattering. In one video reduction, scattered light from the approaching limb biased the measured magnitude drops even though the observers could time the contacts. [Dunham, video reduction, p. 2](https://occultations.org/publications/rasc/2025/Reducing_A_Graze_With_Pymovie_and_Pyote.pdf#page=2) [Local illumination](#which-ridge-is-lit) adds detail where ridges cast shadows.

## Contact timing and observed topography

A prediction starts with terrain and solves for times. A reduction can reverse part of that calculation. The site, stellar solution and measured UTC determine the position of the ray even where the predicted sequence has no corresponding contact.

For each timed disappearance or reappearance, compute the station's projected ray $p_i(t)$ at the recorded reception time. Plot its unwrapped angle around the limb against $h_i=|p_i|-R_0$, height relative to the reference sphere. The point-star contact condition predicts $h_i=L_i(\alpha_i,t)-R_0$. The timing gives an outline point without using the DEM to choose its height. Points from the same event still share the stellar and ephemeris inputs. Recovering the crest depth requires additional geometry. Sōma & Kato document how earlier contacts at similar librations guided placement for the July 2000 graze of 97 Tauri in Florida, where nine observers recorded 65 contacts. [Sōma and Kato, limb profiles from RGO observations](https://www.nao.ac.jp/contents/about/reports/publications-naoj/6-4-1.pdf)

For observations, preserve the station and D/R identity of each point. A timing error moves it along its own track, with displacement $(\dot\alpha_i,\dot h_i)\,\delta t$. A shared catalogue error moves multiple contacts coherently. Connecting successive observed points would assume a terrain shape between crossings.

To test the terrain model, evaluate $C$ at **every observed UTC**. A positive residual in metres means that the model places the star above the skyline at that instant. An uncertainty on the recorded time maps to a range of possible clearances along the track. That range depends on both the shape of the outline and how quickly the ray scans it.

A timing residual requires a further identification. Pair a reported disappearance or reappearance with a calculated crossing at the same station. **Observed minus calculated** is positive if the observer timed it later. If no corresponding crossing can be identified, keep the height residual and leave the timing residual undefined. A model comparison instead reports **trial minus baseline** for the same crossing. [Reduction procedure](data-acquisition.md#compare-a-recording) · [Measured sequences and limitations](https://github.com/jordens/limbward/blob/main/benchmarks/README.md)

When neighbouring stations cross the same feature, differentiating $C(t,x)=0$ along a transect gives $dt/dx=-C_x/C_t$ at a regular contact. Timing differences constrain a local projected slope only to the extent that the association, velocity, clocks and aperture positions are known. Shared errors in stellar position can move all the inferred points together.

Historical profiles can use fitted coordinates. Morrison plotted each contact at its observed UTC, then fitted offsets in both axis angle and height against Watts’ charts. When comparing such an overlay, record which axes were shifted, the direction and units, and whether the shifts were fitted or adopted. The residual at the original UTC measures absolute agreement. A residual after alignment measures agreement in shape. [Morrison (1970), §2.2 and Figs. 3–4](https://doi.org/10.1093/mnras/149.1.81)

## Interpreting a terrain profile

### Projected crests behind the skyline

A station plot can show several crests at one time. To see which one determines the contact, write the height above the ray **before** maximizing as $H_{\mathrm{cut}}(\beta)=R(\beta)\cos\beta-\rho$. The plotted outline $H$ is its maximum. The corresponding depth is $z=R(\beta)\sin\beta$, positive toward the star. Different depths can give the same projected height. Only the highest projected crest determines whether the star is blocked.

For a smooth interior crest the derivative with respect to depth angle vanishes, giving $R'(\beta)=R(\beta)\tan\beta$. A negative second derivative of the projected height suffices for a strict maximum. A rising-to-falling slope can also identify a corner at a patch boundary. The display samples interior crests on a separate depth grid and ranks them by [prominence](https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.peak_prominences.html) within each continuous covered cut. Missing terrain can truncate a crest's measured prominence.

The skyline stores height and signed depth from the same attained terrain sample. Exact ties favour the Earthward sample. Two ridges within the height tolerance can be far apart in depth. A change from Earthward blue to starward red can therefore reflect a change of ridge without a corresponding jump in height. The colour boundary halfway between samples does not determine the instant of the switch.

### Mapping the stellar ray onto lunar terrain

The map uses a fixed frame so that a ridge stays at one position as the line of sight changes. Let $u$ be the body-fixed unit vector to a terrain point and $R(u)$ its radius. With fixed body-frame scan direction $a_{\mathrm{ref}}$ and starward direction $s_{\mathrm{ref}}$, its map position is $X=R_0 u\cdot a_{\mathrm{ref}},\ Y=R_0 u\cdot s_{\mathrm{ref}}$. Its physical depth in a station cut is $z=R(u)u\cdot s_b(t)$. Thus $Y-z=(R_0-R(u))u\cdot s_{\mathrm{ref}}+R(u)\,u\cdot[s_{\mathrm{ref}}-s_b(t)]$. Relief and the change of sightline both contribute. The upper time tick at $t$ sits at $X_0(t)=R_0 n_b(t)\cdot a_{\mathrm{ref}}$, the map coordinate of the instantaneous zero-depth direction. A timestamp applies to its entire meridian. $X_0(t)$ identifies one point on it.

Use the orthographic map to locate a ridge and the station timeline for its UTC. Map coordinates are distances along scan and starward. With distances in kilometres and latitude $\phi$ at the map centre, a unit tangent displacement $v$ changes latitude by $v\cdot N/R_0$ and longitude by $v\cdot E/(R_0\cos\phi)$ radians per kilometre, where $N,E$ are local lunar north and east. Both geographic coordinates generally vary along either map axis.

In the instantaneous cut, a point on the stellar ray is $\rho n_b+z s_b$. Its direction from the lunar centre is $u=n_b\cos\beta+s_b\sin\beta$ with $z=\rho\tan\beta$. Its distance from the centre is $\rho/\cos\beta$. The point lies inside the adopted surface precisely when $R(u)\cos\beta\geq\rho$. For a sphere with $\rho<R_0$ the two edges are at $\pm\arccos(\rho/R_0)$. They meet at zero depth at tangency.

Each occupied depth interval has an Earthward edge (blue) and a starward edge (red). The map shows every crossing bracketed by adjacent known samples. Only a transition between an empty and an occupied cut changes stellar visibility. At a tangency the two edges coincide.

The black stroke marks the highest projected crest, even during a bright interval. A dashed connector marks a change of winning depth between samples. Two ridges can exchange dominance while both sets of edges persist. The contact markers use the crest at the contact epoch.

### Angular coordinates on the station profile

The physical profile shows transverse separation from the light path in kilometres. There are two ways to express it as an angle, depending on whether we want a common comparison scale or a view from a particular telescope.

For interchange, normalized angular height is the same physical height divided by a fixed reference distance of 384,400 km. One normalized arcsecond represents 1,863.62 m. The campaign records that convention in `profile_reference_distance_km`. A physical plot needs no angular conversion. Mean-distance angular units also appear in lunar graze reductions. [Sōma & Kato, reduction constants](https://www.nao.ac.jp/contents/about/reports/publications-naoj/6-4-1.pdf)

For a **geometric apparent angle** in that section, place the eye on the effective stellar chord at the station. For each candidate point evaluate $\operatorname{atan2}(H_{\mathrm{cut}}(\beta),D_\perp(t)+z)$, with $D_\perp(t)=(M(t_m)-O(t))\cdot s$ the station-to-centre-plane range along the chord and $z=R(\beta)\sin\beta$ positive starward. Take the maximum **after** perspective projection for an apparent outline. Two competing ridges can switch order. Since all ranges are positive, the sign of the maximum and its zero crossings agree with the metric test for the same rays and terrain. A full sky image requires the two-dimensional perspective contour. The existing campaign field `height_arcsec_per_km` describes only the centre-plane small-angle scale at closest approach. A 200 km crest depth at 400,000 km changes the point's scale by 0.05%. Physical calculations use their relevant distances, and imported angles retain the convention of their source. [Conversion sheet](profile-conventions.md)

A sky image uses perspective. In lunar coordinates $o=B^T(O-M)$, a smooth surface point $y$ with normal $n$ lies on a candidate apparent contour when $n\cdot(y-o)=0$. For a sphere this gives $y\cdot o=R_0^2$ and apparent angular radius $\arcsin(R_0/|o|)$. The same sphere projects into the stellar shadow plane as a disk of radius $R_0$.

### Which ridge is lit?

A projected crest at $q=L n+zs$ has solar-centre elevation $\arcsin(\hat q\cdot\widehat{S-q})$ above its local horizontal. A positive elevation alone cannot establish direct illumination. Another ridge can block the Sun, and a foreground ridge can hide the surface from the observer.

In the parallel-ray view, take a time and plotted height and traverse the sampled depth meridian from Earth toward the star. The first crossing of that height is the visible surface. Searching the running maximum gives this first crossing even if several valleys and ridges project onto the same pixel. Interpolate the depth angle across that segment and evaluate its DEM radius. Missing foreground samples whose outer-radius bound reaches the pixel make the result unknown.

From that surface point $q$ trace toward the solar centre along unit direction $d$. At distance $l>0$ the ray is blocked wherever $R(\widehat{q+ld})>|q+ld|$. Leaving the outer bounding sphere finishes the ray. A narrow shadow can fall between samples. Gold marks solar-centre visibility, grey marks incomplete coverage. The finite solar disc produces a penumbra, and scattered light can illuminate a geometrically shadowed face. This overlay describes direct sunlight at the terrain resolution. [LOLA polar illumination and horizon modelling](https://pgda.gsfc.nasa.gov/products/69)

## Physical corrections to the ray

### Solar deflection at a finite distance

Klioner treats gravitational light deflection for both distant stars and finite-distance Solar System bodies. Here we need the stellar ray’s intercept at the lunar limb for a fixed telescope aperture. Let $s_0$ be the undeflected direction toward a distant star, and write the Sun-to-ray vector as $b+zs_0$, with $b\perp s_0$ and $r^2=|b|^2+z^2$. For a static solar monopole, $g=2GM_\odot/c^2$. Outside the solar limb the first-order stellar tangent changes by $\delta s=g\,b(1-z/r)/|b|^2$, away from the projected Sun. This tangent includes the bending accumulated from the distant star to the evaluation point.

The intercept correction for a fixed aperture is the integral of this tangent correction over the distance $D_\parallel=(M(t_m)-O(t))\cdot s_0$ along the undeflected ray to the shadow plane. This is shorter than the range $D$ to the lunar centre. Limbward uses $D_\parallel\,\delta s$ with the tangent evaluated at the segment midpoint. Differentiating twice along the ray gives $\delta s''=3g b z/r^5$. With $r_{\min}$ the minimum solar distance along the segment, the midpoint integration error is bounded by $D_\parallel^3\max|\delta s''|/24\leq g(D_\parallel/r_{\min})^3/16$, a few micrometres near 1 au. This bound concerns quadrature of the static first-order term only. At solar quadrature the term itself is about 7.6 m at mean lunar distance. Applying the distant-star rotation separately to the finite-distance lunar ephemeris would remove this physical offset. [Klioner (2003), relativistic astrometry](https://doi.org/10.1086/367593) · [ERFA distant-star solar deflection](https://github.com/liberfa/erfa/blob/master/src/ldsun.c)

### Pressure and correlated timing shifts

An effective displacement of the observing site already appears in lunar occultation reductions. Below 30° lunar elevation, Herald & Gault increased the site altitude for refraction, following the *Explanatory Supplement*. Limbward instead computes the transverse displacement of the ray from the atmospheric column at the aperture. [Herald & Gault, §8.4.5](https://vizier.cfa.harvard.edu/ftp/cats/VI/132C/doc.txt)

For dry hydrostatic air, optical refractivity at fixed wavelength is approximately proportional to mass density, $n-1=K_\lambda\rho$. With $dP=-\rho g\,dh$, the refractivity column above the aperture is $K_\lambda P_{\mathrm{site}}/g$ to leading order. Absolute station pressure measures this column directly. Surface temperature mainly redistributes the same mass in height. Curvature makes the distribution matter at low elevation. [Labriji et al., pressure, temperature and wavelength dependence](https://arxiv.org/html/2203.03459)

Scouting and station predictions use a standard exponential pressure profile, $P(h)=1013.25\exp(-h/8400)$ hPa for aperture height $h$ in metres. A historical plan can supply an absolute pressure reading at a known height. Its ratio to standard pressure at that height scales the column for the array.

The nominal shadow uses the incoming ray's atmospheric displacement at each aperture and epoch. The first-order spherical model integrates the first moment of curvature along the vacuum ray for exponential refractivity with an 8.4 km scale height and a sea-level integrated refractivity of 2.3 m. The displacement points toward the projected local zenith. A pressure perturbation scales this displacement to first order at fixed profile shape. The reported telescope pointing uses airless coordinates.

To reproduce the displacement above the horizon, take unit vectors $u$ toward geodetic zenith and $s$ toward the star along the vacuum ray. Write $\mu=u\cdot s>0$ and measure distance $l$ from the aperture along that ray. The model uses $R=6\,371\,000$ m, $H=8400$ m and $r(l)=\sqrt{R^2+2R\mu l+l^2}$. The refractivity column is $A=(2.3\,\mathrm{m})P_{\mathrm{site}}/P_0$ with $P_0=1013.25$ hPa. Add the following transverse displacement to the vacuum ray intercept.

$$
\Delta\boldsymbol{x}=(u-\mu s)\frac{AR}{H^2}
\int_0^\infty \frac{l}{r(l)}\exp\!\left[-\frac{r(l)-R}{H}\right]\,dl .
$$

Limbward integrates in the variable $(r-R)/H$ with 12-point Gauss–Laguerre quadrature. It applies zero displacement for $\mu\leq 0$.

In the plane-stratified limit, Snell's law gives a first-order horizontal shortfall of $A\tan z\sec^2 z$ at vacuum zenith distance $z$. Projection perpendicular to the ray multiplies this by $\cos z$, giving Wallner’s flat-atmosphere shift $b=A\tan z\sec z$. Labriji et al. compared this expression with ray tracing through a spherical atmosphere and found agreement within 1% up to $z=55^\circ$ for their reference conditions. That comparison tests the flat approximation. The integral above uses spherical geometry and an exponential profile. [Wallner (1976), atmospheric dispersion](https://doi.org/10.1117/12.954746) · [Labriji et al. (2022), Eq. 1 and numerical comparison](https://arxiv.org/abs/2203.03459)

A pressure departure common to an array changes the atmospheric column at all stations. Each station projects that displacement using its own zenith and ray direction. Each crossing then has its own slope and speed. To assess the survival of a shallow feature, vary the shared input across the array and recompute the sequences together. [Trace an issued prediction](data-acquisition.md#tracing-an-issued-prediction)
