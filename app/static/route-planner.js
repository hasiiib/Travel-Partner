(() => {
  "use strict";
  const mapElement=document.getElementById("trip-map"), form=document.getElementById("trip-form");
  if(!mapElement||!form||!window.L)return;
  const status=document.getElementById("route-status"),summary=document.getElementById("route-summary");
  const locationStatus=document.getElementById("location-add-status"),mapTarget=document.getElementById("map-target");
  const csrf=form.querySelector('input[name="csrf_token"]')?.value||"";
  const vehicleMode=document.getElementById("vehicle_mode"),ownVehicle=form.querySelector('[name="offering_own_vehicle"]');
  const stops=document.getElementById("stoppages"),addStop=document.getElementById("add-stoppage");
  const stopTemplate=document.getElementById("stoppage-template");
  const cache=new Map(); let timers=new WeakMap(), sequences=new WeakMap(), refreshTimer=null, routeSequence=0, stopCount=0;
  function syncVehicle(){if(!vehicleMode||!ownVehicle)return;const only=["rickshaw","bus"].includes(vehicleMode.value);ownVehicle.disabled=only;if(only)ownVehicle.checked=false;}
  vehicleMode?.addEventListener("change",syncVehicle);syncVehicle();
  const map=L.map(mapElement,{scrollWheelZoom:false,maxBoundsViscosity:1}).setView([23.7806,90.407],12);
  const bounds=L.latLngBounds([23.669186936,90.328907834],[23.900693388,90.511980992]);map.setMaxBounds(bounds.pad(.04));
  L.tileLayer(mapElement.dataset.tileUrl||"https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png",{maxZoom:19,attribution:mapElement.dataset.tileAttribution||'&copy; OpenStreetMap contributors'}).addTo(map);
  const routeLayer=L.geoJSON(null,{style:{color:"#72dfc1",weight:5,opacity:.9}}).addTo(map),markerLayer=L.layerGroup().addTo(map);
  function allSelects(){return [...form.querySelectorAll(".route-location")];}
  function selectedWaypoints(){return allSelects().filter(s=>s.value).map(s=>{const o=s.options[s.selectedIndex],lat=o.dataset.lat,lon=o.dataset.lon;return{id:s.value,label:o.text.trim(),point:lat&&lon?{lat:Number(lat),lon:Number(lon)}:null,role:s.id==="origin_location_id"?"Starting point":s.id==="destination_location_id"?"Destination":"Stoppage"};});}
  function refreshMapTargets(){const current=mapTarget.value;mapTarget.replaceChildren();const add=(value,label)=>{const o=document.createElement("option");o.value=value;o.textContent=label;mapTarget.append(o);};add("origin_location_id","Starting point");stops.querySelectorAll(".stoppage-point").forEach((row,i)=>add(row.querySelector("select").id,"Stoppage "+(i+1)));add("destination_location_id","Destination");mapTarget.value=[...mapTarget.options].some(o=>o.value===current)?current:"origin_location_id";}
  async function saveLocation(targetId,payload,labelText){const target=document.getElementById(targetId);if(!target)throw Error("Add a stoppage first, then select it on the map.");locationStatus.textContent="Saving selected Dhaka location…";
    const response=await fetch("/api/map/locations",{method:"POST",credentials:"same-origin",headers:{"Content-Type":"application/json","Accept":"application/json","X-CSRFToken":csrf},body:JSON.stringify(payload)});
    const result=await response.json();if(!response.ok)throw Error(result.error||"Could not save this place.");
    let option=[...target.options].find(o=>o.value===String(result.location_id));if(!option){option=document.createElement("option");option.value=String(result.location_id);target.append(option);}
    option.textContent=result.label;option.dataset.lat=String(result.lat);option.dataset.lon=String(result.lon);target.value=String(result.location_id);cache.set(target.value,{lat:result.lat,lon:result.lon});
    const picker=target.closest(".journey-point")||form.querySelector('[data-target="'+targetId+'"]')?.closest(".journey-point");
    const input=picker?.querySelector(".location-query");if(input)input.value=result.label;
    const selected=picker?.querySelector(".selected-location");if(selected)selected.textContent="Selected: "+result.label;
    locationStatus.textContent="Selected "+result.label+".";scheduleRoute();
  }
  async function search(input){const query=input.value.trim(),results=input.closest(".journey-point").querySelector(".location-search-results");const seq=(sequences.get(input)||0)+1;sequences.set(input,seq);results.replaceChildren();if(query.length<2)return;
    const loading=document.createElement("div");loading.className="suggestion-status";loading.textContent="Searching…";results.append(loading);
    try{const r=await fetch("/api/map/geocode?q="+encodeURIComponent(query),{headers:{"Accept":"application/json"},credentials:"same-origin"});const data=await r.json();if(seq!==sequences.get(input))return;if(!r.ok)throw Error(data.error||"Location search unavailable.");results.replaceChildren();
      (data.results||[]).forEach(place=>{const b=document.createElement("button");b.type="button";b.className="place-suggestion";b.role="option";b.textContent=place.label;b.addEventListener("click",async()=>{b.disabled=true;results.replaceChildren();try{await saveLocation(input.dataset.target,{lat:place.lat,lon:place.lon});}catch(e){locationStatus.textContent=e.message;}finally{b.disabled=false;}});results.append(b);});
      if(!results.childElementCount){const empty=document.createElement("div");empty.className="suggestion-status";empty.textContent="No matching place found in Dhaka.";results.append(empty);}
    }catch(e){if(seq===sequences.get(input)){results.replaceChildren();const msg=document.createElement("div");msg.className="suggestion-status";msg.textContent=e.message;results.append(msg);}}
  }
  form.addEventListener("input",e=>{const input=e.target.closest(".location-query");if(!input)return;const results=input.closest(".journey-point").querySelector(".location-search-results");const target=document.getElementById(input.dataset.target);if(target)target.value="";const selected=input.closest(".journey-point").querySelector(".selected-location");if(selected)selected.textContent="Choose a suggestion to confirm this location.";window.clearTimeout(timers.get(input));timers.set(input,window.setTimeout(()=>search(input),320));scheduleRoute();});
  form.addEventListener("keydown",e=>{if(e.target.matches(".location-query")&&e.key==="Enter"){e.preventDefault();const first=e.target.closest(".journey-point").querySelector(".place-suggestion");first?.click();}});
  form.addEventListener("change",e=>{if(e.target.matches(".route-location"))scheduleRoute();});
  addStop.addEventListener("click",()=>{if(stops.querySelectorAll(".stoppage-point").length>=3){locationStatus.textContent="You can add up to three stoppages.";return;}const fragment=stopTemplate.content.cloneNode(true),row=fragment.querySelector(".stoppage-point"),select=row.querySelector("select"),input=row.querySelector("input");stopCount++;select.id="stop_"+stopCount;input.dataset.target=select.id;row.querySelector(".selected-location").dataset.selectedFor=input.id="stop-query-"+stopCount;row.querySelector(".location-search-results").dataset.resultsFor=input.id;row.querySelector("label").htmlFor=input.id;stops.append(fragment);refreshMapTargets();locationStatus.textContent="Stoppage added. Search to select it, or set it on the map.";});
  stops.addEventListener("click",e=>{const button=e.target.closest(".remove-stoppage");if(!button)return;const row=button.closest(".stoppage-point");if(mapTarget.value===row.querySelector("select").id)mapTarget.value="origin_location_id";row.remove();refreshMapTargets();scheduleRoute();});
  mapTarget.addEventListener("change",()=>{locationStatus.textContent="Map clicks will set the "+mapTarget.options[mapTarget.selectedIndex].text.toLowerCase()+".";});
  map.on("click",event=>{const popup=document.createElement("div"),p=document.createElement("p"),b=document.createElement("button");p.textContent="Use this map point as "+mapTarget.options[mapTarget.selectedIndex].text+"?";b.type="button";b.className="secondary-link";b.textContent="Confirm point";b.addEventListener("click",async()=>{b.disabled=true;map.closePopup();try{await saveLocation(mapTarget.value,{lat:event.latlng.lat,lon:event.latlng.lng});}catch(e){locationStatus.textContent=e.message;}});popup.append(p,b);L.popup().setLatLng(event.latlng).setContent(popup).openOn(map);});
  async function geocode(place){if(place.point)return place.point;if(cache.has(place.id))return cache.get(place.id);throw Error("Please select a suggestion for every route location.");}
  function distance(m){return Number.isFinite(Number(m))?(m>=1000?(m/1000).toFixed(1)+" km":Math.round(m)+" m"):"—";}
  function duration(s){const m=Math.round(Number(s)/60);return m>=60?Math.floor(m/60)+" hr "+m%60+" min":m+" min";}
  async function refreshRoute(){const seq=++routeSequence,places=selectedWaypoints();routeLayer.clearLayers();markerLayer.clearLayers();summary.hidden=true;summary.textContent="";if(places.length<2){status.textContent="Choose a starting point and destination to preview your road route.";return;}status.textContent="Calculating road route…";
    try{const points=[];for(const place of places){points.push({place,point:await geocode(place)});if(seq!==routeSequence)return;}const r=await fetch("/api/map/route",{method:"POST",credentials:"same-origin",headers:{"Content-Type":"application/json","Accept":"application/json","X-CSRFToken":csrf},body:JSON.stringify({waypoints:points.map(x=>({lat:x.point.lat,lon:x.point.lon})),mode:"drive"})});const data=await r.json();if(!r.ok)throw Error(data.error||"Road routing unavailable.");if(seq!==routeSequence)return;routeLayer.addData(data);points.forEach(({place,point})=>L.circleMarker([point.lat,point.lon],{radius:6,color:"#0f766e",fillColor:"#5eead4",fillOpacity:1,weight:2}).bindPopup(place.role+": "+place.label).addTo(markerLayer));const b=routeLayer.getBounds();if(b.isValid())map.fitBounds(b.pad(.12));summary.textContent="Road distance: "+distance(data.summary?.distance_m)+" · Estimated driving time: "+duration(data.summary?.duration_s);summary.hidden=false;status.textContent="Road route calculated for your selected locations.";
    }catch(e){if(seq===routeSequence)status.textContent=e.message;}}
  function scheduleRoute(){window.clearTimeout(refreshTimer);refreshTimer=window.setTimeout(refreshRoute,350);}
  window.addEventListener("load",()=>window.setTimeout(()=>{map.invalidateSize();refreshRoute();},150));
})();