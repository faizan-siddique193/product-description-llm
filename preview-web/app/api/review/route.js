export async function POST(request) {
  const raw = await request.text();
  if (raw.length > 5000) return Response.json({detail:"Request too large"},{status:413});
  try {
    const {action, ...body} = JSON.parse(raw);
    if (!["generate","approve","samples"].includes(action)) return Response.json({detail:"Unknown action"},{status:400});
    const response = await fetch(new URL("/" + action, process.env.GROUNDWORK_API), action === "samples" ? {} : {
      method:"POST",
      headers:{"Content-Type":"application/json","x-groundwork-key":process.env.GROUNDWORK_SECRET},
      body:JSON.stringify(body),
      signal:AbortSignal.timeout(45000),
    });
    return Response.json(await response.json(), {status:response.status});
  } catch {
    return Response.json({detail:"Review service unavailable"},{status:503});
  }
}
