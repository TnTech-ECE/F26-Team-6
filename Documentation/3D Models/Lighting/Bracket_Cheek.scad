// B1, single bracket cheek; dimensions in mm. Bench design rev A.
// x is the pivot axis (parallel to the light channel). No printed part is approved for the dock.
$fn=56;
difference(){
 union(){cube([32,24,3]);cube([3,24,24]);}
 translate([-1,12,15]) rotate([0,90,0]) cylinder(h=5,d=4.5);
 hull(){for (y=[7,17]) translate([20,y,-1]) cylinder(h=5,d=3.6);}
}
