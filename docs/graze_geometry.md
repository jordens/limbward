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

How much does the Moon move while the photon crosses the relief? First solve for the [centre light time](https://naif.jpl.nasa.gov/pub/naif/toolkit_docs/C/req/abcorr.html), $D/c=t-t_m$, with $D=\lVert M(t_m)-O(t)\rVert$. Write $\ell=D+z$. At passage the Moon is at $M(t_m-z/c)$. Expanding about $t_m$ gives

$$
O(t)+\ell s_0-M(t_\ell)
\simeq O(t)+D s_0-M(t_m)+z(s_0+v_M/c),
$$

where $v_M$ is the Moon’s **barycentric** velocity at $t_m$. Hence one straight line suffices for uniform translation. Its anchor is the photon position at centre passage. Tilting a line through the telescope would apply the correction across the entire Earth–Moon distance.

At 30 km/s a kilometre of depth can move the relative ray by 0.10 m. Limbward includes this translation and holds orientation fixed at $t_m$. Over $|z|\leq 200$ km, a surface speed of 5 m/s gives at most 3.4 mm of rotation error. An acceleration bounded by $0.01$ m/s² contributes at most $\tfrac12 a(z/c)^2$, below 3 nm. These estimates concern passage across the relief. Errors in the supplied centre and orientation enter separately.

### Which bending changes a contact?

At a geometric contact the star and the adjacent limb share a ray into the aperture. A telescope rotation, observer aberration or common refraction of that direction preserves their coincidence. The recording measures flux against reception time. Back-tracing the stellar ray through the atmosphere selects its path above the air. Relative to the vacuum ray through the same aperture, this path is displaced toward the projected zenith. A timing shift can result even with perfect telescope tracking. One contact alone cannot separate that shift from a stellar-position or skyline error. [Labriji et al. (2022), atmospheric ray displacement](https://arxiv.org/abs/2203.03459)

Let $s$ be the solar-deflected chord direction and $d$ the transverse atmospheric displacement derived [below](#physical-corrections-to-the-ray). The field sheet compares optical corrections in the plane normal to $s$, where $p=P_s\{O(t)-M(t_m)\}+d$. For terrain, substitute the corrected chord in the moving-body equation. With $w=(s+v_M/c)/|s+v_M/c|$ the impact vector becomes

$$
p_{\mathrm{terrain}}=P_w\{O(t)+Ds-M(t_m)+d\}.
$$

The skyline search and lunar angles use this vector and $w$. The physical direction $s$ still determines the atmospheric path and the axes for reporting ray displacements.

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

### When can two stations share a skyline?

Suppose a star reappears through a valley at one telescope. To predict whether a second telescope sees the flash, we must first find when its ray passes the valley. Comparing the rays at the same UTC can put them on opposite sides of a ridge.

We can follow each ray around the Moon by measuring its **axis angle** $\alpha$ eastward from projected lunar north. This gives the angle around the silhouette used in $L(\alpha,t)$. A position angle measured from celestial north would also include the changing orientation of the Moon on the sky.

To construct the angle, rotate the outward radial direction $n$ and the starward direction $s$ into the frame of the lunar digital elevation model (DEM). Write $n_b=B^T n$ and $s_b=B^T s$, using the lunar orientation $B$ at light passage. If $k$ points to lunar north, the projected north and east vectors are $k-(k\cdot s_b)s_b$ and $k\times s_b$. They have equal lengths and $n_b$ is perpendicular to $s_b$, so the angle is

$$
\alpha=\operatorname{atan2}\bigl(n_b\cdot(k\times s_b),n_b\cdot k\bigr).
$$

Equal angles select the same radial line in two views **if the viewing directions agree**. Indeed, projecting the solid Moon $K$ perpendicular to the same $s_b$ gives the same silhouette $P_{s_b}K$ for both stations. Moving the aperture then changes only where its ray falls on that silhouette.

In practice the Moon rotates between the two passages. Even simultaneous observations can have slightly different lunar passage times, and a finite stellar distance $d_\star$ gives differential parallax of order $b/d_\star$ for a baseline of length $b$. At lunar range $D$ this corresponds to a displacement of order $Db/d_\star$.

How much does a change of view matter? Recall that a surface point at depth angle $\beta$ contributes projected radius $R\cos\beta$ and has depth $z=R\sin\beta$. A small rotation within that section changes its projected radius by $-z\,\delta\beta$ to first order. At a depth of 100 km a tilt of one arcsecond gives about 0.48 m. A tilt across the section can bring a neighbouring ridge into view. A single outline contains too little information to reconstruct either effect. We can use it to scout positions and then check the approximation at each telescope.

### The distance–time diagram

A **transect** is a line of possible sites across the grazing track. Imagine calculating each site's dark intervals and stacking them in order of distance along that line. With time horizontal and signed ground distance $x$ vertical, the dark region consists of points where clearance $C(t,x)<0$. Each crossing of its boundary along a horizontal line predicts a contact at that site.

We can estimate this boundary from one reference station at $x=0$. At time $t$ its ray is at radius $\rho$ and the skyline at radius $L$. How far must we walk to bring the ray onto that skyline at the **same axis angle**?

First allow for the change in arrival time. Let $\tau$ be the delay per metre walked. The change in angle from walking a distance $x$ must cancel the change from waiting $\tau x$. To first order this requires $(\partial_x\alpha+\tau\partial_t\alpha)x=0$. During the wait the ray also moves radially. Its total radial displacement per metre walked is therefore

$$
K_\rho=\partial_x\rho+\tau\partial_t\rho,\qquad
\tau=-\frac{\partial_x\alpha}{\partial_t\alpha}.
$$

With a common skyline, the ray must move outwards by $L-\rho$ to reach the boundary. The estimated contact is at ground distance $x\simeq(L-\rho)/K_\rho$ and time $t+\tau x$. Repeating this construction along the scan traces the boundary. If the skyline itself changes with the view, its radial change per metre, $(\partial_x+\tau\partial_t)L$, must also be subtracted from $K_\rho$ in the denominator.

Two divisions limit this approximation. A stalled scan gives no reliable delay, and a small radial response gives a poorly determined ground distance. For a reversing scan or poorly conditioned matched-angle scale, [Limbward](../limbward/transect.py) estimates displacement at fixed time instead. It rejects a transect if even the fixed-time radial response is too small.

Counting intersections at each ground distance gives bands of sites with the same predicted number of crossings. At a band boundary two crossings may merge into a touch. The shaded regional strip joins the widest connected band meeting the chosen crossing threshold on each sampled transect. A road crossing the strip offers a candidate site. The next step is to use its actual aperture height and calculate its own sequence.

### Combining stations on a limb profile

Once the stations are fixed we can reverse the question. Which parts of the outline does each telescope sample? In the distance–time diagram we read across a row at fixed ground distance. On the limb profile we follow a ray whose height relative to the selected telescope can change during the scan.

**Where to plot a contact.** Let station 0 be the selected telescope. At a contact time $t_i$ station $i$ sees angle $\alpha_i(t_i)$. Find the time $t$ when the selected telescope reaches that angle by solving

$$
\alpha_0(t)=\alpha_i(t_i).
$$

Follow angles continuously through the wrap at 360°. If the selected scan is monotone and covers the contact, the solution is unique. The position on the shared plot then corresponds to $t$, while the observer records the contact at $t_i$. The timeline preserves the individual UTCs. When the selected scan reverses or coverage prevents registration, a separate angle plot can still show the tracks against the reference sphere.

**Where to draw the ray.** At the matched angle subtract the selected ray radius $\rho_0(t)$ from every radius. This puts the selected ray at zero, its skyline at $H_0(t)=L_0(t)-\rho_0(t)$ and the other ray at $h_i=\rho_i(t_i)-\rho_0(t)$. If both telescopes see the same outline, an intersection of the other ray with $H_0$ predicts a contact.

How can that intersection disagree with a station's calculated contact? Start with the actual condition $L_i(t_i)=\rho_i(t_i)$ and subtract the same reference radius. Rearranging gives

$$
H_0(t)-h_i+\bigl[L_i(t_i)-L_0(t)\bigr]=0 .
$$

The bracket is the difference between the two skylines at the matched angle. At a predicted contact we can measure it on the plot as $h_i-H_0(t)$. The shared skyline note gives the largest absolute discrepancy at comparable contacts. It includes interpolation in the plotted tracks and tells us nothing about a ridge between those contacts.

**What the crossing count means.** A horizontal line at constant height $h$ crosses the selected skyline wherever $H_0(t)-h$ changes sign. The count panel gives this number for each trial height. Its dashed guides take the station heights at one shared angle near closest approach.

On the profile the dashed tracks show how those heights vary over the scan. Even with identical skylines, a varying height can change the number of crossings. Use the station's own count for its predicted sequence, since it includes both the changing ray height and the station's view over its own time window.

## Computing the skyline and the crossings

The geometry poses two different numerical problems. At each instant we must find a maximum through depth. Across instants we must find every change of state. Improving one calculation cannot recover information missing from the other.

### What surface does the grid define?

A digital elevation model (DEM) gives samples of the surface. Projecting only the sample centres would miss a maximum between them. Even a sphere of radius $R_0$ would appear too small if the nearest centre were at a depth angle $\delta$ from tangency. Its projected radius would be $R_0\cos\delta$.

Limbward treats pixel centres as elevation nodes and interpolates between the four neighbours of each point. On each patch the bilinear height is a convex combination of the corner values. This reproduces a planar slope and joins neighbouring patches continuously. It does not reconstruct relief below the grid scale. For a polar grid the interpolation takes place in native map metres. The global preview uses longitude and latitude. [Barker et al. on the adjusted polar grids](https://doi.org/10.1016/j.pss.2020.105119) describe how the observations constrain the gridded surface.

To evaluate the maximum we need the radial direction in the grid's frame. With $n_b$ and $s_b$ as above, the unit direction along a depth meridian is $u(\beta)=n_b\cos\beta+s_b\sin\beta$. Write $R(u)=R_0+h(u)$ for the reconstructed surface radius. The value at $\beta=0$ gives an attained projected radius $A$. If the surface is bounded above by $R_{\max}$, no angle with $R_{\max}\cos\beta<A$ can improve it. This confines the search to $|\beta|\leq\arccos(A/R_{\max})$. A crop must cover all potentially contributing patches. Missing heights cannot be assumed low.

### Bounding a maximum between grid lines

We have one candidate at zero depth. To rule out a higher crest between grid lines, we need an upper bound on what remains unseen. Split the depth meridian at zero and wherever it crosses an interpolation boundary. Each resulting interval lies in one bilinear patch.

There are two ways to bound the height within an interval of angular width $w$. The highest corner of the patch gives a ceiling $h_{\max}$. We can often lower that ceiling by evaluating the midpoint $m$. If the map distance traversed per radian is at most $V$, any point in the interval lies within map distance $Vw/2$ of the midpoint. A bound $G$ on the magnitude of the height gradient therefore limits the rise above the midpoint to $GVw/2$.

Use the tighter of the two bounds and project it at the angle $\beta_*$ in the interval closest to zero, where the cosine is largest. The result bounds every candidate, even if the tallest point and the point nearest zero are different.

$$
R(u(\beta))\cos\beta
\leq \left[R_0+\min\left(h_{\max},h(u(m))+GVw/2\right)\right]\cos\beta_* .
$$

For a bilinear patch each partial derivative varies linearly across the patch. Bound its magnitude by the larger of the slopes on the two parallel edges, then combine the two derivative bounds in quadrature to obtain $G$. It remains to find the patch boundaries and account for the distance travelled on each map as the depth angle changes.

**Polar terrain.** For hemisphere $k=+1$ north or $-1$ south, the stereographic coordinates are $(X,Y)=2R_0(u_y,-ku_x)/(1+ku_z)$, with $R_0=1\,737\,400$ m. A column at $X=2R_0 e$ lies in the plane $u_y-keu_z=e$. For a row replace $u_y$ by $-ku_x$ and use $e=Y/(2R_0)$. Intersecting these planes with the meridian locates the patch boundaries.

Differentiating the stereographic coordinates along the unit sphere gives a projection speed of $2R_0/(1+ku_z)$. Since $u$ moves at unit speed, $|u_z(\beta)-u_z(0)|\leq|\beta|$. In a band of half-width $b$ we can use $V=2R_0/(1+ku_z(0)-b)$ when the denominator is positive.

The polar search uses an outer radius of 1,750 km, above the [published lunar high point](https://lroc.im-ldi.com/images/249). It first applies the corner bound to whole blocks of patches. A block whose best possible projection falls below an attained radius cannot contain a better crest. Only the remaining blocks need individual patch tests.

**Global terrain.** In cylindrical coordinates the column at longitude $\lambda$ has normal $n_\lambda=(-\sin\lambda,\cos\lambda,0)$. Solve $u(\beta)\cdot n_\lambda=0$ on the appropriate meridian and $u_z(\beta)=\sin\phi$ for latitude $\phi$. Longitude wraps. At each pole the height is the mean of the nearest latitude ring, so the longitude variation tapers to zero in the last half cell. [LOLA grid registration](https://ode.rsl.wustl.edu/moon/pagehelp/Content/Missions_Instruments/LRO/LOLA/GDR/GDRDEM.htm)

On the global grid a radian of longitude covers less ground near a pole. At colatitude $\theta$ the arc length on the unit sphere is $\sin\theta$ times the longitude increment. To bound the gradient per radian of arc, divide the longitude derivative by the smallest sine of colatitude in the patch. In the last half cell the longitude derivative decreases linearly to zero at the pole. The ratio $\theta/\sin\theta$ increases away from the pole, so the outer ring bounds the ratio throughout that cap (using distance from the nearer pole as $\theta$). In this metric the meridian has unit speed.

**Stopping rule.** Shubert showed how a bound on the rate of change can bracket a global maximum on an interval. Here the bilinear patch slopes and projection supply the upper bound above, and midpoint evaluations give attained radii. The [terrain solver](../limbward/terrain.py) bisects intervals whose upper bounds exceed the largest attained value by more than 0.03 m. At termination the returned value lies within 0.03 m of the maximum of the reconstructed surface, up to floating-point rounding. DEM error, subpixel relief and time sampling enter separately. [Shubert (1972), bounded one-dimensional maximization](https://doi.org/10.1137/0709036)

**What the tolerance buys.** If the surface were exactly spherical, the candidate at zero depth would already be the maximum. With relief, the search limits how much higher another crest on the interpolated surface could be. What if the grid itself is wrong?

If two radius reconstructions differ by at most $\epsilon$ throughout the contributing sector, their envelopes differ by at most $\epsilon$. Multiplication by $\cos\beta$ and taking a maximum both preserve the uniform bound. If the true surface has a slope bound $G$ over a footprint of diameter $a$, its height range there is at most $Ga$, so no point differs from the area mean by more than that. The slopes of the interpolated patches alone cannot establish this bound for the true surface. Real LOLA pixels combine binned and interpolated measurements. Their physical error needs independent evidence. Subpixel ridges can create real contacts absent from the model.

### What does the time grid resolve?

Each station's scan centres on its own closest approach. Between successive samples $(t_i,C_i)$ and $(t_{i+1},C_{i+1})$ the [contact solver](../limbward/clearance.py) interpolates clearance linearly. For opposite signs, solving for zero gives

$$
t_c=t_i+(t_{i+1}-t_i)\frac{C_i}{C_i-C_{i+1}} .
$$

An exact zero at a knot belongs to both adjoining segments. If both neighbours are hidden, that single zero does not create a flash. When the window begins or ends inside a dark interval the endpoint stays flagged as clipped. The solver converts station times to seconds from the common project epoch only after establishing the local sequence.

Equal signs at successive samples establish the state of the straight line joining them. Can a ridge still interrupt the view? For example, $C(t)=320t^2-0.10$ in metres with $t$ in seconds gives the same positive clearance at $t=\pm0.025$ s. Between those samples the star is hidden for $2\sqrt{0.10/320}=0.0354$ s. An endpoint difference alone gives no warning.

**Excluding a crossing.** Suppose clearance can change by at most $V$ metres per second, including across switches between ridges. At any time inside a step of duration $h$, the distances in time to the two endpoints add to $h$. Applying the rate bound from both ends and averaging gives

$$
\bar C-e_s-Vh/2\ \le C(t)\le\ \bar C+Vh/2,
$$

where $\bar C$ is the mean of the computed endpoint clearances. The skyline search can underestimate height by up to $e_s$, so computed clearance can err high. If this interval excludes zero, the state is settled. Otherwise the solver bisects until the temporal contribution $Vh/2$ fits its allowance. Indeed at fraction $f$ of the step, linear interpolation weights the endpoint errors by $1-f$ and $f$. The time contribution is at most $2f(1-f)Vh\le Vh/2$. This argument also covers corners. It bounds clearance error near zero even when a short excursion remains undetected.

**Obtaining the rate.** Write $a(t)$ and $b(t)$ for the body-fixed radial and starward axes. At fixed depth angle $\beta$, the terrain direction $a\cos\beta+b\sin\beta$ moves no faster than $|\dot a|+|\dot b|$. If the surface height changes by at most $G$ metres per radian, projection by $\cos\beta$ and maximization over depth preserve that bound. The [station solver](../limbward/station_prediction.py) therefore needs a rate at least as large as

$$
\sup|\dot\rho|+G\sup\left(|\dot a|+|\dot b|\right).
$$

The [terrain model](../limbward/terrain.py) bounds each bilinear derivative by the steepest adjacent node difference in that coordinate. For a polar crop it applies the largest inverse stereographic scale across the crop. For a global grid it bounds the slopes by latitude strip, including the longitude seam and the taper to each pole. The meridian normal limits the latitudes reachable on its great circle. The search includes the additional angular sweep to the nearest sample.

The motion estimate is **conditional**. For a vector with acceleration bounded by $A$, its derivative differs from the step secant by at most $Ah/2$, by averaging the derivative differences along the step. We assume 10 m/s² separately for radius and for the sum of axis accelerations scaled by the outer lunar radius. For scale, even uniform transverse motion at 2 km/s around a 1,737 km impact radius gives a curvature term $v^2/\rho$ of 2.3 m/s². This allowance is an engineering assumption for smooth graze tracks. The solver records the resulting rate in metres per second as `sampling_comparison.rate_limit`. If adjacent clearances change faster than this rate permits even allowing for the skyline search tolerance, the entire interval remains suspect. Subdivision can locate crossings but cannot undo the original contradiction.

**What the checks mean.** The [solver](../limbward/clearance.py) records the total duration in seconds of intervals that contradict the rate or still need subdivision when the search stops. Overlaps count once in `sampling_comparison.unresolved`. The solver independently evaluates clearance at interpolated contact UTCs and inserts failed checks as new samples for a bounded number of retries. The final signed residuals in `contact_clearance` measure agreement with the computed skyline. A small residual alone says nothing about crossings elsewhere in the window. The field sheet names each station with unresolved time or an excessive contact residual.

The separate grid comparison measures how much refinement changed the result. For hidden times $F$ and $G$ before and after refinement, the duration of $(F\setminus G)\cup(G\setminus F)$ includes unmatched intervals. A vanishingly short dip contributes a vanishingly short disagreement.

### What does a ten-centimetre budget cover?

The target is 0.10 m of **numerical displacement conditional on the adopted inputs and physical model**. At a smooth edge, dividing a radial clearance error by the length of its transverse gradient converts it to a normal displacement. The gradient has unit radial component, so the radial bound is conservative. Add the three allowances directly because their signs can coincide.

| Calculation | Allowance | What limits the estimate |
|---|---:|---|
| Ray and passage epoch | 0.02 m | At barycentric speed below 32 km/s the centre light-time iteration contracts by at most $32/c$ with $c$ in km/s. Two updates from a 1.4 s lag leave less than 0.6 mm of centre displacement in exact arithmetic. Across 200 km of depth, frozen rotation contributes up to 3.4 mm under the speed assumption above. The solar midpoint and atmospheric integral add micrometres and submillimetres respectively. These checks cover individual terms. |
| Skyline on the interpolated DEM | 0.03 m | One-sided search bound on covered cells. Where the ray lies within the search tolerance of a candidate skyline, a tighter search prevents millimetre changes in the attaining sample from imitating brief flashes. |
| Clearance interpolation near a crossing | 0.05 m | Conditional on the rate bound and successful subdivision. Check unresolved time and the independent contact residuals. |

To check the combined ray approximations, the [Spica comparison](../benchmarks/spica.py) traces photons at 73 sites along the published graze path. It integrates the atmospheric displacement, uses finite-distance solar deflection and evaluates the Moon’s position and orientation at each photon’s passage time. At the centre distance and 200 km on either side, the largest perpendicular distance from the solver’s line in lunar coordinates was 2.7 mm or less. This checks the 20 mm allowance on that path. Both calculations share the same physical inputs.

The saved prediction records the allowances under `provenance.numerical_allowances`. A calculation can meet all three and still disagree with an observation. To decide what to improve, compare the first neglected term with the uncertainty of the input it affects. For example, the [atmospheric integral](#pressure-and-correlated-timing-shifts) is accurate to 0.163 mm at standard pressure within the adopted model. A 1% column error can move the ray hundreds of times farther. A pressure measurement can therefore help where finer integration would have little effect.

| Adopted model | Scale at the ray | What remains uncertain |
|---|---|---|
| [Fixed WGS84 aperture and daily Earth orientation](#aperture-positioning-sensitivity) | A metre of height projects to $\cos a$ metres. A UT1 error of 1 ms moves an equatorial station up to 0.465 m. | Use the actual survey, antenna offset, frame epoch and daily orientation uncertainties. At 5 mm/year an uncorrected 20-year displacement alone reaches 0.10 m. |
| [Space motion and first-order covariance](#uncertainty-on-the-stellar-cut) | $D\,\delta\theta$ gives 0.10 m at 0.054 mas at mean range, or 0.0054 mas/year accumulated over ten years. | The linear covariance omits perspective acceleration. A wrong component or unmodelled orbit can bias every station. |
| DE440 lunar frame and [interpolated relief](#uncertainty-in-the-blocking-ridge) | A centre error projects at most at full scale. A rotation of 12 mas moves a surface point about 0.10 m. Registration error along a slope changes height by slope times distance. | Use matching ephemeris and orientation frames. The pixel RMS describes only part of the terrain error. |
| First-order bending in a spherical exponential atmosphere | For displacement $B$, a fractional column error $\delta P/P$ contributes $B\,\delta P/P$ at fixed profile. | A 10 m displacement changes by 0.10 m per 1% pressure error. Wavelength and vertical structure also affect the shift. |
| Reference systems and gravity | At station radius $R_E$, terms of order $R_E(v_E/c)^2$ can reach 0.06 m. A distant intervening mass at impact parameter $b$ contributes roughly $4GMD/(c^2b)$ near alignment. | Direct addition of the geocentric station vector and barycentric Earth position is approximate. The solver includes solar deflection. Unmodelled frame terms and close planetary alignments preclude a general absolute guarantee. [Reference systems](https://aa.usno.navy.mil/downloads/Circular_179.pdf) · [Light deflection](https://doi.org/10.1086/367593) |
| [Instantaneous geometric crossing](#from-geometric-clearance-to-brightness) | A time offset $\delta t$ contributes $v_n\delta t$ at normal speed $v_n$. An exposure of length $E$ averages over $\lvert v_n\rvert E$. | Check timestamp convention and model the light curve before attributing a residual to geometry. |

A 0.10 m normal displacement corresponds to 1 ms at 100 m/s normal speed. Near tangency that conversion fails. If the clearance error is bounded by $b$ throughout a window, the two states can differ only where $|C|\leq b$. For $C=k(t-t_0)^2/2$ with $k>0$, this interval lasts $2\sqrt{2b/k}$. Its duration remains meaningful when the perturbed curve has no crossing. For station placement, use the [ground projection](#from-the-shadow-plane-to-the-ground) instead. A 0.10 m transverse error along the projected stellar azimuth corresponds to 0.58 m on level ground at 10° altitude.

The field sheet compares terrain and stellar timing scales only over contacts where both are available. A finite displacement by one pixel-height RMS and a propagated stellar standard deviation have different meanings. Their medians identify which of those two effects matters more at that station. They cannot establish a combined confidence interval.

## How reliable is a contact time?

Suppose a smaller time step leaves both contacts of a flash unchanged. We have evidence that the sampled prediction is stable. Would the flash still occur if the telescope were a few metres farther across the track, or the star slightly farther north? Both changes move the ray relative to the terrain. Each can affect the two contacts differently.

At a regular crossing we found that a small change in clearance shifts the contact by $\delta t\simeq-\delta C/C_t$, where $C_t$ is the rate of change of clearance along the track. Now collect the uncertain inputs in a vector $b$. Write $C_b$ for the row of clearance derivatives with respect to those inputs at fixed time. Since $\delta C\simeq C_b\,\delta b$, the row $g=-C_b/C_t$ gives the timing response per unit change in each input.

For an interval from $t_1$ to $t_2$, the same input change $\delta b$ acts at both ends. The duration changes by $(g_2-g_1)\delta b$. If the input errors have covariance $\Sigma_b$, the [first-order law of uncertainty propagation](https://www.bipm.org/documents/20126/2071204/JCGM_100_2008_E.pdf/cb0ef43f-baa5-11cf-3f85-4dcd86f77bd6#page=33) then gives

$$
\sigma_t^2\simeq g\Sigma_b g^T,\qquad
\sigma_{t_2-t_1}^2\simeq(g_2-g_1)\Sigma_b(g_2-g_1)^T .
$$

A common time translation cancels from the duration. A common shift of the star across a ridge may instead move the two endpoints in opposite directions. Combining separate standard errors as though the endpoints were independent loses that distinction.

### Aperture positioning sensitivity

A survey tells us where the telescope stands. To turn its position error into a timing error, take $b$ to be the local east, north and up coordinates in metres. The field sheet gives the outward and clockwise ray displacement per metre along each of these axes at closest approach. Recall [why both components matter](#reading-a-ray-displacement). The outward component changes the ray radius, while the clockwise component moves the ray along a potentially sloping ridge.

At the contact itself, use those two effects to compute $C_b$, then divide by $-C_t$ to obtain seconds per metre. The exported rate of skyline rise relative to the ray is already $-C_t$, positive at a regular disappearance. The coefficients at closest approach alone cannot give a timing error for every contact.

What position error should we propagate? Suppose a survey gives the root mean square (RMS) horizontal distance error $h$ and the vertical standard deviation $v$. For centred, isotropic horizontal errors, the two horizontal variances sum to $h^2$ and are equal. If the vertical error is independent, this gives $\Sigma_b=\operatorname{diag}(h^2/2,h^2/2,v^2)$. A receiver's confidence radius needs its stated probability and error model to convert to an RMS distance. Horizontal and vertical dilution of precision (HDOP and VDOP) are dimensionless and require a ranging-error scale. [ESA positioning error definitions](https://gssc.esa.int/navipedia/index.php/Positioning_Error)

Even an exact survey fixes the aperture only in Earth coordinates. An error in Earth rotation changes its position relative to the star. Multiply a UT1 error in seconds by Earth's angular speed to get a rotation angle, then by the distance to the rotation axis to get the east–west displacement. The two polar-motion components act about their respective terrestrial axes. The field sheet gives the published uncertainties for the UTC day of closest approach. These orientation errors are shared across the array, with each aperture responding according to its location. [Astropy IERS tables](https://docs.astropy.org/en/stable/utils/iers.html)

### Uncertainty on the stellar cut

A change in the adopted stellar direction moves every telescope's ray. We can understand its effect at one station by drawing the displaced ray on the original limb profile. As in the [comparison between stations](#combining-stations-on-a-limb-profile), first match the position around the limb, then compare heights.

**From ray displacement to timing.** At time $t$ let the displacement be $a_r$ outwards and $a_t$ clockwise in the shadow plane. Let $v_r$ and $v_t$ be the corresponding components of the nominal ray velocity. To reach the displaced ray's position along the limb, the nominal ray needs an extra time $\tau=a_t/v_t$. In that time it also moves outwards by $v_r\tau$. The displaced ray is therefore at height $y=a_r-v_r\tau$ above the nominal ray at the matched position.

On the nominal profile the skyline height above the ray is $H=L-\rho$. If the outline stays fixed during this short shift, the displaced ray at reception time $t$ meets the skyline where $H(t+\tau)=y$. Let $t_c$ be the original contact, so $H(t_c)=0$. Expanding at $t=t_c+\delta t$ gives

$$
H'(t_c)(\delta t+\tau)\simeq y,\qquad
\delta t\simeq\frac{y}{H'(t_c)}-\tau .
$$

For a purely radial displacement this recovers the earlier result because $H'=-C_t$. For a displacement along the velocity vector the ray follows the original track a little ahead of schedule. Then $y=0$ and the contact occurs earlier by $\tau$. These two limits explain why a small uncertainty in plotted height can coexist with a substantial uncertainty in UTC.

**From a catalogue to ray displacement.** The stellar solution gives two angular coordinates, two components of proper motion and a parallax. Over the years since the catalogue epoch, an error in proper motion accumulates into a position error. An error in parallax also changes the direction seen from the observer's location in the Solar System.

Use east and north coordinates on the tangent plane at the catalogue position. Let $\delta\theta_0$ and $\delta\mu$ be the two-component errors in position and proper motion, $\delta\varpi$ the parallax error and $T$ the elapsed time in years. Write $b_\perp$ for the observer's barycentric position projected onto that plane in astronomical units. To first order, the angular error at the event is

$$
\delta\theta=\delta\theta_0+T\,\delta\mu-b_\perp\,\delta\varpi .
$$

Convert the angles to radians, resolve the result along the outward and clockwise axes, and multiply by the station–Moon separation along the ray to obtain $a_r$ and $a_t$ in metres. This propagation of errors holds the catalogue basis fixed and neglects perspective acceleration. The nominal finite-distance solution propagates space motion separately. [Gaia epoch propagation and covariance, §4.1.7](https://gea.esac.esa.int/archive/documentation/GDR3/Data_processing/chap_cu3ast/sec_cu3ast_intro/ssec_cu3ast_intro_tansforms.html)

The five errors can be correlated. To propagate their covariance $\Sigma_b$, choose a matrix $A$ satisfying $AA^T=\Sigma_b$. Each column represents one input perturbation. Together the columns reproduce the given covariance. Limbward uses the symmetric square root of the correlation matrix with each row scaled by its catalogue standard error.

Pass each column through the displacement and timing equations above. The five signed timing shifts form a row $gA$ whose squared length is $gAA^Tg^T=g\Sigma_b g^T$. Thus the length is the formal timing standard deviation. Using the same columns for all contacts lets us subtract the two rows **before** taking the length for a duration or a difference between stations. The [saved stellar uncertainties](data-acquisition.md#stellar-uncertainties-in-a-project) preserve this information.

**What the estimates cover.** The field sheet reports the largest standard deviation of $y$ over the scan. A stall or reversal makes the conversion from tangential distance to a time shift unreliable, so Limbward omits the estimate in that case.

A contact time needs a second check because the division by $H'$ assumes a locally straight crossing. Limbward examines both sides of the contact out to three times the height uncertainty divided by $|H'|$, or one time step if longer. It reports the timing response only if the sampled curve covers this interval, crosses once, remains monotone and stays within 25% of the linear prediction. This tests the local approximation. A change that removes the crossing requires a new calculation of the sequence.

The catalogue covariance also leaves out systematic errors. Gaia Data Release 3 uses the astrometry of the earlier EDR3 release. Using binaries and open clusters, Cantat-Gaudin & Brandt measured a magnitude-dependent proper-motion bias reaching 80 microarcseconds per year for Gaia magnitudes 11–13. A bias of that size sustained for ten years displaces the ray by about 1.5 m at mean lunar range. [Cantat-Gaudin & Brandt (2021), bright-source frame rotation](https://arxiv.org/abs/2103.07432) · [Gaia DR3 release documentation](https://gea.esac.esa.int/archive/documentation/GDR3/index.html) · [Gaia archive column definitions](https://gea.esac.esa.int/archive/documentation/GDR3/Gaia_archive/chap_datamodel/sec_dm_main_source_catalogue/ssec_dm_gaia_source.html)

### Uncertainty in the blocking ridge

The preceding calculation moved the ray. Now hold the ray fixed and ask how far the blocking ridge might move. NASA supplies an RMS height error for each grid cell. Barker et al. obtained this error by simulating elevation models at different effective resolutions and pixel scales. The reference is the true **pixel-average** height. An unresolved summit can rise above that average. [NASA adjusted polar products](https://pgda.gsfc.nasa.gov/products/90) · [Barker et al. (2023), §3](https://doi.org/10.3847/PSJ/acf3e1)

A cell's radial height error projects onto the outline in the same way as its radius. Suppose the crest that sets the skyline at a contact moves coherently by one RMS error $e$ in either direction. At depth angle $\beta$ the projected shift is $h=\pm e\cos\beta$. We can recover the projection factor from the crest's projected radius $L$ and depth $z$ as $\cos\beta=L/\sqrt{L^2+z^2}$.

Raising the outline by $h$ reduces the original clearance $C(t)$ by $h$. The new contact therefore solves $C(t)=h$. For a small shift at a regular crossing this gives $dt/dh=1/C'(t)$. For the finite trial we can instead follow the sampled clearance curve in both time directions until it reaches the two trial levels.

If both levels are reached before the curve turns, take the larger absolute timing shift. The field sheet gives the range of these shifts across the array. If the curve turns first, a pair of contacts may disappear. If the calculation window ends first, the data run out before we can tell. Both cases explain the asterisk beside an affected interval.

This trial follows one crest. A competing ridge may take over as the first one recedes. Assigning a probability to that change would require the joint errors of the contributing terrain cells. Even if the same ridges remain in view, a duration uncertainty would require the correlation between the errors at the two ends.

A correction applied to the nominal prediction, a trial displacement and a statistical uncertainty answer different questions. In particular, when a trial creates or destroys a contact pair it no longer makes sense to quote a timing shift for both contacts. Report whether the interval survives, its duration and its peak separation under the same change to the shared inputs.

## Illumination and the recorded signal

A calculation can reproduce the geometry of a bright interval and still leave its detectability uncertain. The shadow has a diffraction pattern, the camera integrates light over a finite exposure and the lunar surface contributes background. These effects enter at different stages of interpreting a recording.

### From geometric clearance to brightness

MacMahon proposed timing a star’s disappearance to measure its diameter. Eddington calculated that even a point source fades over a finite time through lunar-limb diffraction. Diameter information survives in the fringe shape, averaged over exposure, pupil and passband. In three occultations of Aldebaran, the extended stellar disk washed out most fringes. The light curves constrained the diameter but could not also determine the local limb slope from the fringe rate. [MacMahon (1908), diameter proposal](https://doi.org/10.1093/mnras/69.2.126) · [Eddington (1909), diffraction calculation](https://doi.org/10.1093/mnras/69.3.178) · [Richichi et al., Aldebaran observations and rate fits, §3](https://academic.oup.com/mnras/article/464/1/231/2194696)

How far from a geometric contact does diffraction matter? For a point source at wavelength $\lambda$ and an edge at distance $D$ from the telescope, the characteristic distance in the shadow plane is the **Fresnel length** $F=\sqrt{\lambda D/2}$. At 550 nm and a lunar range of 384,400 km this is 10.3 m, or 5.5 milliarcseconds as seen from Earth.

For a straight opaque edge let $x$ be signed perpendicular distance from the edge, positive on the clear side. In units of $F$, write $u=x/F$. The intensity relative to the unobstructed star is

$$
I(u)=\tfrac12\left[(\tfrac12+C_F(u))^2+(\tfrac12+S_F(u))^2\right],
$$

where $C_F$ and $S_F$ are the cosine and sine Fresnel integrals. Both vanish at zero. Thus at geometric contact the intensity is already down to one quarter. An observer timing the half-intensity point would measure a different instant.

**How close is the edge?** The field sheet measures separation radially. On a slope, the shortest path to the edge runs obliquely to that radius. For a smooth outline $r=L(\alpha)$, an angular step $d\alpha$ moves the edge by $L\,d\alpha$ along the limb and $L'\,d\alpha$ radially. Projecting the radial clearance $C$ onto the local normal gives

$$
x\simeq C\left[1+(L'/L)^2\right]^{-1/2}.
$$

On a level outline $x\simeq C$. On a steep ridge the perpendicular distance can be much smaller. Even at a corner the same-angle skyline point supplies an upper bound on the shortest distance. This is why the contact table marks a complete flash or dip with **†** when its greatest sampled radial separation is below one Fresnel length at 550 nm. At every sampled instant the star is then close to an edge. A larger radial peak leaves the perpendicular distance uncertain, and a clipped interval can hide the true peak.

**Can the camera resolve the transition?** At a regular crossing the pattern moves by one Fresnel length in time $F/|\dot x|$. During an exposure of duration $t_{\mathrm{exp}}$ the camera averages over a distance $|\dot x|t_{\mathrm{exp}}$. A stellar disk of angular diameter $\theta_\star$ in radians spreads the pattern over another distance $D\theta_\star$. Compare both distances with $F$ to judge how much fringe detail can survive.

At a tangency the normal speed vanishes, so we must follow the curved trajectory through the pattern. A ridge switch, another nearby edge or curvature on the Fresnel scale can require propagation from the two-dimensional projected aperture. Independently applying a straight-edge fringe to every D and R can give a fictitious intervening plateau. [Richichi & Glindemann (2012), diffraction at an irregular lunar limb](https://doi.org/10.1051/0004-6361/201118476)

### When the star has a companion

Two components contribute light in proportion to their fluxes in the observing band. If they cross the same straight edge, multiplying the delay between crossings by the normal speed gives their projected separation along the normal. Dividing by the range converts it to an angle. Richichi et al. measured projected separations down to 7.5 milliarcseconds in a near-infrared lunar occultation survey. [Richichi et al. (2011), 184 lunar occultations](https://arxiv.org/abs/1105.4816)

At larger separations the second component can pass behind another ridge. Predicting the combined signal then requires a track for each component and their flux ratio. An orbit of the combined centre of light alone cannot supply these. Gaia can flag multiple systems, but selection limits which systems appear in its catalogue. The renormalised unit weight error (RUWE) describes the quality of the astrometric fit. It cannot specify the component positions. [Gaia input selection](https://gea.esac.esa.int/archive/documentation/GDR3/Data_analysis/chap_cu4nss/sec_cu4nss_intro/ssec_cu4nss_intro_inputfiltering.html) · [Gaia NSS caveats](https://gea.esac.esa.int/archive/documentation/GDR3/Data_analysis/chap_cu4nss/sec_cu4nss_combined/sec_cu4nss_combined_caveat.html)

For a known pair, the Washington Double Star Catalog (WDS) gives component identifiers, measured epochs, separations and position angles. An orbit from ORB6 can supply an event-epoch prediction. For a stellar disk, the JMDC compilation distinguishes measured uniform-disk and limb-darkened diameters. Use the observing band and preserve the measurement uncertainty. [Washington Double Star Catalog](https://crf.usno.navy.mil/wdstext) · [ORB6](https://crf.usno.navy.mil/wds-orb6) · [JMDC](https://cdsarc.cds.unistra.fr/viz-bin/ReadMe/II/345?format=html)

### How close is the sunlit surface?

The fraction of the Moon illuminated tells little about the background next to a particular star. At closest approach the spherical illuminated fraction is $(1+\hat S\cdot\hat O_m)/2$, where $S$ and $O_m$ point from the lunar centre to the Sun and the observer and hats denote unit vectors. To locate the light relative to the star we need the terminator, the boundary between the sunlit surface and the night side. [USNO lunar phase](https://aa.usno.navy.mil/faq/moon_phases)

At the terminator the direction from a surface point $q$ to the Sun is tangent to the sphere. The outward normal is parallel to $q$, so $q\cdot(S-q)=0$, or $q\cdot S=R^2$ for a sphere of radius $R$. To see that point from the telescope requires $q\cdot(O_m-q)\geq0$. These conditions select the visible arc of the terminator.

The report gives the minimum apparent angular separation from the apparent limb at the graze position angle to the visible sunlit surface, including arc endpoints. A sunlit tangent has zero gap. Published graze predictions also report **cusp angle**, measured around the limb from a cusp to the graze point. The glare estimate uses the shortest angular distance on the sky. [RASNZ guide to graze predictions](https://www.occultations.org.nz/graze/grazplan.htm)

The field sheet gives the angular gap to the sunlit surface. The background reaching the stellar aperture also depends on atmospheric and instrumental scattering. In one video reduction, scattered light from the approaching limb biased the measured magnitude drops even though the observers could time the contacts. [Dunham, video reduction, p. 2](https://occultations.org/publications/rasc/2025/Reducing_A_Graze_With_Pymovie_and_Pyote.pdf#page=2) [Local illumination](#which-ridge-is-lit) adds detail where ridges cast shadows.

## Contact timing and observed topography

A prediction starts with terrain and solves for times. A reduction can reverse part of that calculation. The site, stellar solution and measured UTC determine the position of the ray even where the predicted sequence has no corresponding contact.

For each recorded disappearance or reappearance at station $i$, project the stellar ray into the shadow plane at the recorded reception time $t$. Its intercept $p_i(t)$ gives both the axis angle $\alpha_i$ and the distance from the lunar centre. Subtract the reference sphere radius $R_0$ to plot the ray height $|p_i|-R_0$ against angle.

If the timing identifies a geometric contact of a point star, the ray just touches the outline. Its height therefore estimates $L_i(\alpha_i,t)-R_0$ independently of the elevation grid. Points from the same event still share the stellar and ephemeris inputs, and a single point cannot locate the crest in depth.

Such points can guide a later observation when the visible face of the Moon has nearly the same orientation (libration). Sōma & Kato document how earlier contacts guided placement for the July 2000 graze of 97 Tauri in Florida, where nine observers recorded 65 contacts. [Sōma and Kato, limb profiles from RGO observations](https://www.nao.ac.jp/contents/about/reports/publications-naoj/6-4-1.pdf)

Keep each point labelled with its station and whether the star disappeared or reappeared. A timing error $\delta t$ moves the point along that station's track. Its angle changes by $\dot\alpha_i\,\delta t$ and its height above the fixed sphere by $\dot\rho_i\,\delta t$, since $\rho_i=|p_i|$. A shared catalogue error moves multiple contacts coherently. Connecting successive observed points would assume a terrain shape between crossings.

To test the terrain model, evaluate $C$ at **every observed UTC**. A positive residual in metres means that the model places the star above the skyline at that instant. An uncertainty on the recorded time maps to a range of possible clearances along the track. That range depends on both the shape of the outline and how quickly the ray scans it.

A timing residual requires a further identification. Pair a reported disappearance or reappearance with a calculated crossing at the same station. **Observed minus calculated** is positive if the observer timed it later. If no corresponding crossing can be identified, keep the height residual and leave the timing residual undefined. A model comparison instead reports **trial minus baseline** for the same crossing. [Reduction procedure](data-acquisition.md#compare-a-recording) · [Measured sequences and limitations](https://github.com/jordens/limbward/blob/main/benchmarks/README.md)

When neighbouring stations cross the same feature, differentiating $C(t,x)=0$ along a transect gives $dt/dx=-C_x/C_t$ at a regular contact. Timing differences constrain a local projected slope only to the extent that the association, velocity, clocks and aperture positions are known. Shared errors in stellar position can move all the inferred points together.

Historical profiles can use fitted coordinates. Morrison plotted each contact at its observed UTC, then fitted offsets in both axis angle and height against Watts’ charts. When comparing such an overlay, record which axes were shifted, the direction and units, and whether the shifts were fitted or adopted. The residual at the original UTC measures absolute agreement. A residual after alignment measures agreement in shape. [Morrison (1970), §2.2 and Figs. 3–4](https://doi.org/10.1093/mnras/149.1.81)

Together these tests tell us what a recording can establish. An isolated timing constrains one point on the projected outline, subject to the adopted ray and the way the contact was timed. A sequence tests whether the predicted gaps exist at the observed times. Several stations can trace how those gaps change across the limb. Even a close fit leaves the depth of the blocking terrain ambiguous.

## Interpreting a terrain profile

To investigate which ridge could have produced a contact, return to the depth search. The station plot shows what reaches the outline. The terrain map locates the candidates on the Moon. The following sections explain how to move between these views and how the result changes when viewed from the telescope.

### Projected crests behind the skyline

A station plot can show several crests at one time. To see which one determines the contact, write the height above the ray **before** maximizing as $H_{\mathrm{cut}}(\beta)=R(\beta)\cos\beta-\rho$. The plotted outline $H$ is its maximum. The corresponding depth is $z=R(\beta)\sin\beta$, positive toward the star. Different depths can give the same projected height. Only the highest projected crest determines whether the star is blocked.

For a smooth interior crest the derivative with respect to depth angle vanishes, giving $R'(\beta)=R(\beta)\tan\beta$. A negative second derivative of the projected height suffices for a strict maximum. A rising-to-falling slope can also identify a corner at a patch boundary. The display samples interior crests on a separate depth grid and ranks them by [prominence](https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.peak_prominences.html) within each continuous covered cut. Missing terrain can truncate a crest's measured prominence.

The skyline stores height and signed depth from the same attained terrain sample. Exact ties favour the Earthward sample. Two ridges within the height tolerance can be far apart in depth. A change from Earthward blue to starward red can therefore reflect a change of ridge without a corresponding jump in height. The colour boundary halfway between samples does not determine the instant of the switch.

### Mapping the stellar ray onto lunar terrain

Why does a ridge stay fixed on the map while its depth changes on the profile? The map uses axes fixed on the Moon. The profile measures depth along the instantaneous line of sight. They agree only under particular conditions.

Let $u$ be the direction from the lunar centre to a point on the surface, expressed in lunar coordinates. The map places the point on a reference sphere of radius $R_0$, then projects it onto two fixed axes, $a_{\mathrm{ref}}$ along the scan and $s_{\mathrm{ref}}$ toward the star at the reference epoch. The map coordinates are

$$
X=R_0 u\cdot a_{\mathrm{ref}},\qquad Y=R_0 u\cdot s_{\mathrm{ref}}.
$$

At time $t$ the physical depth is $z=R(u)u\cdot s_b(t)$, where $R(u)$ is the actual model radius and $s_b(t)$ the starward direction in lunar coordinates. Subtracting gives

$$
Y-z=(R_0-R(u))u\cdot s_{\mathrm{ref}}+R(u)\,u\cdot[s_{\mathrm{ref}}-s_b(t)] .
$$

The first term comes from relief and the second from the changing view. Both vanish for a smooth reference sphere seen from the reference direction.

To find a contact on this map, follow the entire section through the Moon at the contact time. The upper time tick marks just one point on it. It sits at $X_0(t)=R_0 n_b(t)\cdot a_{\mathrm{ref}}$, where $n_b(t)$ points radially outwards in the instantaneous shadow plane. A ridge at another depth on that section can lie to either side of the tick.

The map axes also differ from geographic east and north. With distances in kilometres and latitude $\phi$ at the map centre, a unit tangent displacement $v$ changes latitude by $v\cdot N/R_0$ and longitude by $v\cdot E/(R_0\cos\phi)$ radians per kilometre, where $N,E$ are local lunar north and east. Both geographic coordinates generally vary along either map axis.

In the instantaneous cut, a point on the stellar ray is $\rho n_b+z s_b$. Its direction from the lunar centre is $u=n_b\cos\beta+s_b\sin\beta$ with $z=\rho\tan\beta$. Its distance from the centre is $\rho/\cos\beta$. The point lies inside the adopted surface precisely when $R(u)\cos\beta\geq\rho$. For a sphere with $\rho<R_0$ the two edges are at $\pm\arccos(\rho/R_0)$. They meet at zero depth at tangency.

Each occupied depth interval has an Earthward edge (blue) and a starward edge (red). The map shows every crossing bracketed by adjacent known samples. Only a transition between an empty and an occupied cut changes stellar visibility. At a tangency the two edges coincide.

The black stroke marks the highest projected crest, even during a bright interval. A dashed connector marks a change of winning depth between samples. Two ridges can exchange dominance while both sets of edges persist. The contact markers use the crest at the contact epoch.

### Angular coordinates on the station profile

The physical profile shows transverse separation from the light path in kilometres. There are two ways to express it as an angle, depending on whether we want a common comparison scale or a view from a particular telescope.

For interchange, normalized angular height is the same physical height divided by a fixed reference distance of 384,400 km. One normalized arcsecond represents 1,863.62 m. The campaign records that convention in `profile_reference_distance_km`. A physical plot needs no angular conversion. Mean-distance angular units also appear in lunar graze reductions. [Sōma & Kato, reduction constants](https://www.nao.ac.jp/contents/about/reports/publications-naoj/6-4-1.pdf)

For a **geometric apparent angle**, the near side of the Moon subtends a larger angle per metre than the far side. Put the eye at the station on the effective stellar chord. The distance along that chord to the plane through the lunar centre is $D_\perp=(M(t_m)-O(t))\cdot s$. A crest at depth $z$ is another $z$ along the chord. Its transverse height above the ray is $H_{\mathrm{cut}}(\beta)=R(\beta)\cos\beta-\rho$, so its angle above the ray in this section is

$$
\operatorname{atan2}\bigl(H_{\mathrm{cut}}(\beta),D_\perp+z\bigr).
$$

A 200 km depth difference at 400,000 km changes the angular scale by about 0.05%. That can reverse the order of two nearly equal crests, so take the maximum **after** perspective projection. Every range is positive, however, so the projected maximum has the same sign and zero crossings as the metric maximum. The campaign field `height_arcsec_per_km` gives the small-angle scale at the centre plane at closest approach. For other conventions see [Comparing lunar limb profiles](profile-conventions.md).

A sky image uses perspective. In lunar coordinates $o=B^T(O-M)$, a smooth surface point $y$ with normal $n$ lies on a candidate apparent contour when $n\cdot(y-o)=0$. For a sphere this gives $y\cdot o=R_0^2$ and apparent angular radius $\arcsin(R_0/|o|)$. The same sphere projects into the stellar shadow plane as a disk of radius $R_0$.

### Which ridge is lit?

A projected crest at $q=L n+zs$ has solar-centre elevation $\arcsin(\hat q\cdot\widehat{S-q})$ above its local horizontal. A positive elevation alone cannot establish direct illumination. Another ridge can block the Sun, and a foreground ridge can hide the surface from the observer.

In the parallel-ray view, take a time and plotted height and traverse the sampled depth meridian from Earth toward the star. The first crossing of that height is the visible surface. Searching the running maximum gives this first crossing even if several valleys and ridges project onto the same pixel. Interpolate the depth angle across that segment and evaluate its DEM radius. Missing foreground samples whose outer-radius bound reaches the pixel make the result unknown.

From that surface point $q$ trace toward the solar centre along unit direction $d$. At distance $l>0$ the ray is blocked wherever $R(\widehat{q+ld})>|q+ld|$. Leaving the outer bounding sphere finishes the ray. A narrow shadow can fall between samples. Gold marks solar-centre visibility, grey marks incomplete coverage. The finite solar disc produces a penumbra, and scattered light can illuminate a geometrically shadowed face. This overlay describes direct sunlight at the terrain resolution. [LOLA polar illumination and horizon modelling](https://pgda.gsfc.nasa.gov/products/69)

## Physical corrections to the ray

The [station calculation](#which-bending-changes-a-contact) used $p=P_s(O-M)+d$ for the intercept in the shadow plane. Here $O$ is the aperture at reception and $M$ the lunar centre at light passage. Solar gravity bends the ray over the whole path, so we need an effective direction $s$ for the segment between Earth and Moon. The dense part of the atmosphere lies close to the telescope, so we describe its effect by the lateral displacement $d$ of the incoming path above the air.

### Solar deflection at a finite distance

Klioner treats gravitational light deflection for both distant stars and finite-distance Solar System bodies. Here we need the stellar ray’s intercept at the lunar limb for a fixed telescope aperture. Let $s_0$ be the undeflected direction toward a distant star, and write the Sun-to-ray vector as $b+zs_0$, with $b\perp s_0$ and $r^2=|b|^2+z^2$. For a static solar monopole, $g=2GM_\odot/c^2$. Outside the solar limb the first-order stellar tangent changes by $\delta s=g\,b(1-z/r)/|b|^2$, away from the projected Sun. This tangent includes the bending accumulated from the distant star to the evaluation point.

The intercept correction for a fixed aperture is the integral of this tangent correction over the distance $D_\parallel=(M(t_m)-O(t))\cdot s_0$ along the undeflected ray to the shadow plane. This is shorter than the range $D$ to the lunar centre. Limbward uses $D_\parallel\,\delta s$ with the tangent evaluated at the segment midpoint.

How accurate is the midpoint approximation? Differentiating twice along the ray gives $\delta s''=3g b z/r^5$. Since $2|b|\,|z|\leq |b|^2+z^2=r^2$, the midpoint error over a segment whose minimum distance to the Sun is $r_{\min}$ satisfies

$$
\frac{D_\parallel^3}{24}\max|\delta s''|
\leq \frac{g}{16}\left(\frac{D_\parallel}{r_{\min}}\right)^3 .
$$

Near Earth's orbit this bounds the integration error in the static first-order term to a few micrometres. The correction itself is much larger. At a solar elongation of 90° it is about 7.6 m at mean lunar distance. Applying the distant-star rotation separately to the finite-distance lunar ephemeris would remove this physical offset. [Klioner (2003), relativistic astrometry](https://doi.org/10.1086/367593) · [ERFA distant-star solar deflection](https://github.com/liberfa/erfa/blob/master/src/ldsun.c)

### Pressure and correlated timing shifts

An effective displacement of the observing site already appears in lunar occultation reductions. Below 30° lunar elevation, Herald & Gault increased the site altitude for refraction, following the *Explanatory Supplement*. Limbward instead computes the transverse displacement of the ray from the atmospheric column at the aperture. [Herald & Gault, §8.4.5](https://vizier.cfa.harvard.edu/ftp/cats/VI/132C/doc.txt)

For dry hydrostatic air, optical refractivity at fixed wavelength is approximately proportional to mass density, $n-1=K_\lambda\rho$. With $dP=-\rho g\,dh$, the refractivity column above the aperture is $K_\lambda P_{\mathrm{site}}/g$ to leading order. Absolute station pressure measures this column directly. Surface temperature mainly redistributes the same mass in height. Curvature makes the distribution matter at low elevation. [Labriji et al., pressure, temperature and wavelength dependence](https://arxiv.org/html/2203.03459)

Scouting and station predictions use a standard exponential pressure profile, $P(h)=1013.25\exp(-h/8400)$ hPa for aperture height $h$ in metres. A historical plan can supply an absolute pressure reading at a known height. Its ratio to standard pressure at that height scales the column for the array.

The nominal shadow uses the incoming ray's atmospheric displacement at each aperture and epoch. The first-order spherical model integrates the first moment of curvature along the vacuum ray for exponential refractivity with an 8.4 km scale height and a sea-level integrated refractivity of 2.3 m. The displacement points toward the projected local zenith. A pressure perturbation scales this displacement to first order at fixed profile shape. The reported telescope pointing uses airless coordinates.

To reproduce the displacement above the horizon, take unit vectors $u$ toward geodetic zenith and $s$ toward the star along the vacuum ray. Write $\mu=u\cdot s>0$ and measure distance $l$ from the aperture along that ray. The model uses $R=6\,371\,000$ m, $H=8400$ m and $r(l)=\sqrt{R^2+2R\mu l+l^2}$. The refractivity column is $A=(2.3\,\mathrm{m})P_{\mathrm{site}}/P_0$ with $P_0=1013.25$ hPa.

Why does the distance $l$ enter the integral? A small deflection at distance $l$ from the telescope changes the arrival position by $l$ times the deflection angle to first order. To reach the same aperture, the incoming ray must start that much farther toward the zenith. For an exponential refractivity $n-1=(A/H)\exp[-(r-R)/H]$, the magnitude of the radial gradient is $(n-1)/H$. The local outward radial vector is $(Ru+ls)/r$. Projecting it perpendicular to $s$ leaves $R(u-\mu s)/r$. Weighting the transverse gradient by the distance to the aperture gives the displacement

$$
\Delta\boldsymbol{x}=(u-\mu s)\frac{AR}{H^2}
\int_0^\infty \frac{l}{r(l)}\exp\!\left[-\frac{r(l)-R}{H}\right]\,dl .
$$

Can we evaluate this without numerical quadrature? Set $x=(r-R)/H$ and $\epsilon=H/R$. The scalar multiplying $u-\mu s$ becomes

$$
\frac A\epsilon\int_0^\infty e^{-x}\left(1-
\frac{\mu}{\sqrt{\mu^2+2\epsilon x+\epsilon^2x^2}}\right)dx .
$$

Near the horizon $2\epsilon x$ competes with $\mu^2$. Keep both and expand only in $r_*=\epsilon^2x^2/(\mu^2+2\epsilon x)$. Put $q=\mu/\sqrt{2\epsilon}$ and $S=1-\sqrt{\pi}\,q\,\mathrm{erfcx}(q)$, where $\mathrm{erfcx}(q)=e^{q^2}\mathrm{erfc}(q)$. Substitution of $\sqrt{q^2+x}$ gives the leading integral $S$. Integrating the linear correction by parts gives the scalar used in the solver,

$$
A\left[\frac S\epsilon+\frac{\tfrac12-q^2+(2q^4+2q^2-\tfrac12)S}{4}\right].
$$

The remainder of $(1+r_*)^{-1/2}$ after the linear term lies between zero and $3r_*^2/8$. Using $\int_0^\infty x^2e^{-x}dx=2$ bounds the displacement error by

$$
\frac{3A\epsilon}{16}\max_{y\geq0}\frac{\sqrt y}{(1+y)^{5/2}},
\qquad y=\frac{\mu^2}{2\epsilon x}.
$$

The maximum at $y=1/4$ gives less than 0.163 mm at standard sea-level pressure, scaling linearly with pressure. This bounds the evaluation of the exponential model. A 1% error in the column already shifts a 10 m displacement by 0.10 m. Pressure, wavelength and the actual vertical profile therefore matter much more than additional integration precision. The search uses the continuous tangent limit at the horizon. Station scans require the star above the horizon at both ends.

In the plane-stratified limit, Snell's law gives a first-order horizontal shortfall of $A\tan z\sec^2 z$ at vacuum zenith distance $z$. Projection perpendicular to the ray multiplies this by $\cos z$, giving Wallner’s flat-atmosphere shift $b=A\tan z\sec z$. Labriji et al. compared this expression with ray tracing through a spherical atmosphere and found agreement within 1% up to $z=55^\circ$ for their reference conditions. That comparison tests the flat approximation. The integral above uses spherical geometry and an exponential profile. [Wallner (1976), atmospheric dispersion](https://doi.org/10.1117/12.954746) · [Labriji et al. (2022), Eq. 1 and numerical comparison](https://arxiv.org/abs/2203.03459)

A pressure departure common to an array changes the atmospheric column at all stations. Each station projects that displacement using its own zenith and ray direction. Each crossing then has its own slope and speed. To measure the effect on a shallow feature, vary the shared input across the array and compare clearances at common UTCs. [Trace an issued prediction](data-acquisition.md#tracing-an-issued-prediction)
